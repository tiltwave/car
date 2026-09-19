"use client";

import { useState } from "react";
import { defaultThemeId, themes, themeIds } from "@carsharing/design";
import { useTheme } from "../../../components/theme-provider";
import { Button, Card, TextField } from "../../../components/ui";

export default function ThemePreview() {
  const { themeId, selectTheme } = useTheme();
  const theme = themes[themeId];
  const [notice, setNotice] = useState("");
  const [showError, setShowError] = useState(false);
  const palette = [
    ["Primary", theme.colors.primary], ["Canvas", theme.colors.canvas],
    ["Gray band", theme.colors.band], ["Card", theme.colors.card],
    ["Text", theme.colors.text], ["Accent", theme.colors.accent],
  ];

  return (
    <>
      <header className="border-b border-border">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-5 sm:px-10">
          <a href="#main" className="text-xl font-semibold tracking-tight">Car Sharing<span className="text-primary">.</span></a>
          <span className="text-sm text-muted">Design foundation <span aria-hidden="true">/</span> Themes</span>
        </div>
      </header>

      <main id="main" className="mx-auto max-w-6xl px-6 py-10 sm:px-10 sm:py-14">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-5">
          <div>
            <p className="mb-3 text-sm font-medium text-muted">WEB & MOBILE · SHARED DESIGN</p>
            <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">Theme preview</h1>
            <p className="mt-4 max-w-xl text-muted">Choose a palette. Try the controls. Keep the same experience.</p>
          </div>
          <span className="rounded-full bg-band px-4 py-2 text-sm">Component examples · not live account forms</span>
        </div>

        <fieldset>
          <legend className="mb-3 text-sm font-medium">Choose your theme</legend>
          <div className="grid gap-4 sm:grid-cols-2">
            {themeIds.map((id) => (
              <label key={id} className="theme-option rounded-card bg-card p-5 sm:p-6">
                <div className="flex items-center justify-between gap-3">
                  <span className="flex flex-wrap items-center gap-3">
                    <span className="text-lg font-semibold">{themes[id].name}</span>
                    {id === defaultThemeId && <span className="rounded-full bg-band px-2.5 py-1 text-xs font-medium">Default</span>}
                  </span>
                  <input type="radio" name="theme" value={id} checked={themeId === id}
                    onChange={() => selectTheme(id)} className="theme-radio shrink-0" />
                </div>
                <p className="mt-2 text-sm text-muted">{themes[id].description}</p>
                <div className="mt-5 flex items-center gap-2" aria-hidden="true">
                  {[themes[id].colors.primary, themes[id].colors.band, themes[id].colors.text, themes[id].colors.accent].map((color, index) => (
                    <span key={index} className="h-7 w-7 rounded-full border border-border" style={{ backgroundColor: color }} />
                  ))}
                  <span className="ml-2 text-sm text-muted">{themes[id].colors.primary}</span>
                </div>
              </label>
            ))}
          </div>
        </fieldset>

        <p className="mt-4 text-sm text-muted" role="status">{theme.name} is active. Your preference is remembered in this browser.</p>

        <section aria-labelledby="examples-heading" className="mt-10 rounded-card bg-band p-5 sm:p-8">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
            <h2 id="examples-heading" className="text-xl font-semibold tracking-tight">The theme, in practice</h2>
            <a href="#palette" className="inline-flex min-h-11 items-center text-sm font-medium text-link underline-offset-4 hover:underline">View color palette <span aria-hidden="true" className="ml-2">↗</span></a>
          </div>
          <div className="grid items-start gap-5 lg:grid-cols-2">
            <Card>
              <p className="mb-2 text-sm text-muted">01 / Form controls</p>
              <h3 className="mb-6 text-2xl font-semibold tracking-tight">A simple introduction.</h3>
              <form className="grid gap-5" onSubmit={(event) => {
                event.preventDefault();
                setNotice("Preview complete. No account was created and no data was sent.");
              }}>
                <TextField id="example-name" label="Your name" placeholder="Enter your name" autoComplete="off"
                  hint="Example field. Nothing you enter is saved." />
                <TextField id="example-email" label="Email address" type="email" placeholder="name@example.com" autoComplete="off"
                  error={showError ? "Example error: enter a valid email address." : undefined} />
                <label className="flex min-h-11 items-center gap-3 text-sm">
                  <input type="checkbox" checked={showError} onChange={(event) => setShowError(event.target.checked)}
                    className="h-5 w-5 shrink-0 accent-primary" />
                  Show an example validation error
                </label>
                <div className="flex flex-wrap gap-3">
                  <Button type="submit">Preview feedback</Button>
                  <Button variant="secondary" type="reset" onClick={() => { setShowError(false); setNotice(""); }}>Reset example</Button>
                </div>
                <p className="text-sm text-muted">Account registration and sign-in will be connected in the next UI task.</p>
              </form>
              <div role="status" className={notice ? "mt-5 rounded-xl bg-success-surface p-4 text-sm text-success" : ""}>{notice}</div>
            </Card>

            <div className="grid gap-5">
              <Card>
                <p className="mb-2 text-sm text-muted">02 / Actions & highlights</p>
                <h3 className="text-2xl font-semibold tracking-tight">Familiar at every step.</h3>
                <div className="my-6 flex flex-wrap gap-3">
                  <Button onClick={() => setNotice("Primary action previewed. No data was sent.")}>Primary action</Button>
                  <Button variant="secondary" onClick={() => setNotice("Secondary action previewed. No data was sent.")}>Secondary</Button>
                  <Button disabled>Unavailable</Button>
                </div>
                <div className="flex flex-wrap items-center gap-3 border-t border-border pt-5">
                  <span className="rounded-full bg-accent px-3 py-1.5 text-sm font-medium text-on-accent">Cover photo</span>
                  <span className="text-sm text-muted">A small highlight, not a photo approval status.</span>
                </div>
              </Card>
              <div className="rounded-card bg-inverse p-6 text-on-inverse sm:p-8">
                <p className="mb-2 text-sm">03 / Inverse surface</p>
                <h3 className="text-2xl font-semibold tracking-tight">Room for the details.</h3>
                <p className="mt-3 text-base">The same palette supports light cards and darker sections, without changing the whole app to dark mode.</p>
              </div>
            </div>
          </div>
        </section>

        <section id="palette" aria-labelledby="palette-heading" className="scroll-mt-8 py-10">
          <h2 id="palette-heading" className="text-xl font-semibold tracking-tight">{theme.name} palette</h2>
          <div className="mt-6 grid grid-cols-2 gap-5 sm:grid-cols-3 lg:grid-cols-6">
            {palette.map(([name, color]) => (
              <div key={name}>
                <div className="mb-3 h-16 rounded-2xl border border-border" style={{ backgroundColor: color }} aria-hidden="true" />
                <p className="text-sm font-medium">{name}</p>
                <p className="mt-1 font-mono text-sm text-muted">{color}</p>
              </div>
            ))}
          </div>
        </section>
        <footer className="flex flex-wrap justify-between gap-3 border-t border-border pt-6 text-sm text-muted">
          <span>One shared palette. Platform-appropriate screens.</span>
          <span>Car Sharing · Theme example</span>
        </footer>
      </main>
    </>
  );
}
