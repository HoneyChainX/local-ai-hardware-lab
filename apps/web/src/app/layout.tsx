import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RunAtlas AI — Know Your Machine. Know Your AI.",
  description:
    "Open-source AI hardware literacy. Explore local model memory needs, compatibility and explicit assumptions before you buy or run.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
