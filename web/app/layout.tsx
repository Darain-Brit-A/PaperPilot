import "./globals.css";

export const metadata = { title: "PaperPilot", description: "Exam copilot over your past papers and notes" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
