import "./globals.css";

export const metadata = {
  title: "Prof. Moo",
  description: "Pasteurization assistant for QA and Production",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
