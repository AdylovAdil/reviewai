import "./globals.css";

export const metadata = {
  title: "ReviewAI — аналитика отзывов",
  description: "Аналитическая платформа обратной связи клиентов",
};

export default function RootLayout({ children }) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
