import type { Metadata } from "next";
import Link from "next/link";
import { Brand } from "../../components/AppShell";

export const metadata: Metadata = { title: "Log in | ReKarachi" };

const entrances = [
  ["/home", "User", "Report garbage and sell household scrap."],
  ["/kabari", "Kabari", "Browse scrap listings and offer a rate per kg."],
  ["/management", "Management", "Cleanup team sign-in. Approved account only."],
];

export default function Login() {
  return (
    <div className="shell">
      <header><Brand /></header>
      <main>
        <h1 className="page-title">How will you use ReKarachi?</h1>
        <div className="grid gap-4 md:grid-cols-3">
          {entrances.map(([href, name, text]) => (
            <Link key={href} href={href} className="panel link-panel">
              <h2>{name}</h2>
              <p className="muted">{text}</p>
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}
