import { Show, SignInButton, SignUpButton, UserButton } from "@clerk/nextjs";
import Image from "next/image";
import Link from "next/link";
import { Suspense } from "react";
import ApiStatus from "./ApiStatus";

export default function Home() {
  return (
    <div className="shell">
      <header>
        <div className="brand">
          <Image src="/mark.svg" alt="" width={42} height={42} />
          ReKarachi
        </div>
        <div className="flex flex-wrap items-center justify-end gap-x-3 gap-y-1">
          <ApiStatus />
          <Link href="/management" className="text-sm font-semibold">Management</Link>
          <Suspense>
            <Show when="signed-out">
              <SignInButton mode="modal">
                <button type="button">Sign in</button>
              </SignInButton>
              <SignUpButton mode="modal">
                <button type="button" className="border border-emerald-700">
                  Sign up
                </button>
              </SignUpButton>
            </Show>
            <Show when="signed-in">
              <UserButton />
            </Show>
          </Suspense>
        </div>
      </header>
      <main>
        <section className="hero">
          <div className="intro">
            <p className="location">
              <svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24">
                <path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z" />
                <circle cx="12" cy="10" r="2.6" />
              </svg>
              Karachi, Pakistan
            </p>
            <h1>Clean Karachi.<br /><span>Earn from waste.</span></h1>
            <p className="summary">
              Report waste on your street or find a local buyer for your household scrap.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link className="primary" href="/login">Get started</Link>
              <Link className="secondary" href="/hotspots">View waste hotspots</Link>
            </div>
          </div>
          <Image className="scene" src="/karachi.svg" alt="" width={720} height={500} loading="eager" />
        </section>
        <section className="services" aria-labelledby="services-heading">
          <h2 id="services-heading">What do you need?</h2>
          <div className="cards">
            <article>
              <div className="symbol">
                <svg aria-hidden="true" viewBox="0 0 32 32">
                  <path d="M3 11q0-2 2-2h5l2-4h8l2 4h5q2 0 2 2v14q0 2-2 2H5q-2 0-2-2Z" />
                  <circle cx="16" cy="18" r="5.5" />
                  <path d="M24 13h1" />
                </svg>
              </div>
              <div>
                <h3><Link href="/report">Report garbage</Link></h3>
                <p>Share a photo and location, then follow the cleanup from start to finish.</p>
              </div>
            </article>
            <article>
              <div className="symbol">
                <svg aria-hidden="true" viewBox="0 0 32 32">
                  <path d="m3 9 13-6 13 6v14l-13 6-13-6Zm0 0 13 6 13-6M16 15v14M10 6l13 6v6" />
                </svg>
              </div>
              <div>
                <h3><Link href="/sell">Sell scrap</Link></h3>
                <p>Compare offers per kilogram from local kabaris and choose your buyer.</p>
              </div>
            </article>
          </div>
        </section>
      </main>
    </div>
  );
}
