import { IBM_Plex_Sans, Newsreader, Noto_Sans_Tamil } from "next/font/google";
import Link from "next/link";
import AuthGate from "@/components/AuthGate";
import "./globals.css";

const body = IBM_Plex_Sans({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-body" });
const head = Newsreader({ subsets: ["latin"], variable: "--font-head" });
const tamil = Noto_Sans_Tamil({ subsets: ["tamil"], variable: "--font-tamil" });

export const metadata = { title: "PaperPilot", description: "Exam copilot over your past papers and notes" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${body.variable} ${head.variable} ${tamil.variable}`}>
      <body>
        <header className="border-b-2 border-ink print:hidden">
          <div className="mx-auto flex max-w-4xl items-baseline gap-3 px-4 py-3">
            <Link href="/" className="font-serif text-2xl font-semibold">
              Paper<span className="text-pen">Pilot</span>
            </Link>
            <p className="text-muted hidden text-sm sm:block">Past papers in, a study plan out.</p>
          </div>
        </header>
        <main className="mx-auto max-w-4xl px-4 py-6">
          <AuthGate>{children}</AuthGate>
        </main>
      </body>
    </html>
  );
}
