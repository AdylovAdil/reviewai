import "./globals.css";

export const metadata = {
  title: "ReviewAI",
  description: "Анализ тональности отзывов клиентов",
};

export default function RootLayout({ children }) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
