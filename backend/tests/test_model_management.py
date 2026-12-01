import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from app.analysis import LocalRussianNlpClassifier, MODEL_ID
from app.download_model import download_model


class ModelManagementTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.cache_patch = patch("app.analysis.CACHE_DIR", Path(self.temporary_directory.name))
        self.cache_patch.start()
        self.classifier = LocalRussianNlpClassifier()

    def tearDown(self):
        self.cache_patch.stop()
        self.temporary_directory.cleanup()

    def create_cached_snapshot(self) -> Path:
        snapshot = (
            Path(self.temporary_directory.name)
            / f"models--{MODEL_ID.replace('/', '--')}"
            / "snapshots"
            / "test-revision"
        )
        snapshot.mkdir(parents=True)
        (snapshot / "config.json").write_text(json.dumps({"model_type": "test"}), encoding="utf-8")
        return snapshot

    def test_model_status_distinguishes_unavailable_downloaded_and_loaded(self):
        self.assertEqual(self.classifier.status["state"], "unavailable")

        self.create_cached_snapshot()
        self.assertEqual(self.classifier.status["state"], "downloaded")

        self.classifier._pipeline = object()
        self.assertEqual(self.classifier.status["state"], "loaded")

    def test_inference_without_local_snapshot_fails_without_downloading(self):
        snapshot_download = Mock(side_effect=AssertionError("API inference must not download models"))
        hub = types.ModuleType("huggingface_hub")
        hub.snapshot_download = snapshot_download

        with patch.dict(sys.modules, {"huggingface_hub": hub}):
            with self.assertRaisesRegex(RuntimeError, "Модель не скачана"):
                self.classifier.predict("Очень вкусно")

        snapshot_download.assert_not_called()
        self.assertEqual(self.classifier.status["state"], "unavailable")

    def test_inference_loads_only_local_model_files(self):
        snapshot = self.create_cached_snapshot()
        tokenizer_loader = Mock(return_value=object())
        model_loader = Mock(return_value=object())
        predictor = Mock(return_value=[{"label": "positive", "score": 0.95}])
        pipeline_factory = Mock(return_value=predictor)

        class FakeTokenizer:
            from_pretrained = tokenizer_loader

        class FakeModel:
            from_pretrained = model_loader

        transformers = types.ModuleType("transformers")
        transformers.AutoTokenizer = FakeTokenizer
        transformers.AutoModelForSequenceClassification = FakeModel
        transformers.pipeline = pipeline_factory

        with patch.dict(sys.modules, {"transformers": transformers}):
            self.assertEqual(self.classifier.predict("Очень вкусно"), ("positive", 0.95))

        tokenizer_loader.assert_called_once_with(snapshot, local_files_only=True)
        model_loader.assert_called_once_with(snapshot, local_files_only=True)
        pipeline_factory.assert_called_once()
        predictor.assert_called_once_with("Очень вкусно", truncation=True, max_length=256)
        self.assertEqual(self.classifier.status["state"], "loaded")

    def test_explicit_download_command_allows_network_download(self):
        snapshot_download = Mock(return_value="C:/model-cache/snapshot")
        hub = types.ModuleType("huggingface_hub")
        hub.snapshot_download = snapshot_download

        with patch.dict(sys.modules, {"huggingface_hub": hub}), patch(
            "app.download_model.CACHE_DIR", Path(self.temporary_directory.name)
        ):
            result = download_model()

        self.assertEqual(result, "C:/model-cache/snapshot")
        snapshot_download.assert_called_once_with(
            MODEL_ID,
            cache_dir=Path(self.temporary_directory.name),
            local_files_only=False,
        )


if __name__ == "__main__":
    unittest.main()
