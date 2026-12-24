import Link from "next/link";
import AppShell from "../../components/AppShell";

const links = [
  ["/report", "Report garbage", "Send a photo and location to the cleanup team."],
  ["/sell", "Sell scrap", "Get offers per kilogram from local kabaris."],
  ["/my-reports", "My reports", "Follow the cleanups you asked for."],
  ["/my-listings", "My listings", "Compare offers and confirm pickups."],
  ["/hotspots", "Hotspots", "See which areas have the most open reports."],
];

export default function Home() {
  return (
    <AppShell role="user" title="What do you need?">
      <div className="grid gap-4 md:grid-cols-2">
        {links.map(([href, name, text]) => (
          <Link key={href} href={href} className="panel link-panel">
            <h2>{name}</h2>
            <p className="muted">{text}</p>
          </Link>
        ))}
      </div>
    </AppShell>
  );
}
