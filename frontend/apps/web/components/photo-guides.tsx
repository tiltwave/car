// Theme-aware vector illustrations: guidance only, never pretend listing photos.
function CarGuide({ view, label }: { view: number; label: string }) {
  return <svg role="img" aria-label={label} viewBox="0 0 200 130" className="h-28 w-full text-primary" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
    {view === 1 || view === 3 ? <>
      <path d="M38 90V68l10-13 11-30h82l11 30 10 13v22Z" />
      <path d="m57 52 9-21h68l9 21ZM38 68h124M42 90v16h20V90m76 0v16h20V90" />
      {view === 1 ? <><path d="M48 70h23v10H48Zm81 0h23v10h-23ZM82 73h36m-36 7h36" /><path d="m30 52 13 2m114 0 13-2" /></> : <><path d="M45 65h26v12H45Zm84 0h26v12h-26ZM85 77h30v9H85Z" /><path d="M70 43h59m-81 42h22m60 0h22" /></>}
    </> : view === 2 ? <>
      <path d="m19 82 11-25 29-26 62-5 35 23 26 16v34l-45 18-118-17Z" />
      <path d="m34 55 28-18 53-4 22 25-48 12ZM124 34l25 18 19 13-24-5Z" />
      <path d="m89 70 48 5 45-10m-45 10v42M25 78l53 7v12l-54-8Zm65 9 37 4v10l-37-4Zm56-9 27-10v10l-27 10Z" />
      <path d="m148 90 28-11m-116 24v10m102-15v12" /><ellipse cx="41" cy="105" rx="9" ry="12" /><ellipse cx="162" cy="103" rx="8" ry="13" />
    </> : view === 4 ? <>
      <path d="M20 27h160v78M20 27v78m3-53h151M37 45l10-13h108l16 13" />
      <circle cx="65" cy="61" r="19" /><circle cx="65" cy="61" r="5" /><path d="m48 54 17 7 16-9m-16 9v18M95 57h37v20H95Zm45 1h23" />
      <path d="M36 122v-22q0-15 14-15h32q14 0 14 15v22M43 84V72m44 12V72m17 39h18V83h-16m20 37h45V89h-29v31" />
    </> : <>
      <path d="M26 109V61q0-10 12-10h124q12 0 12 10v48ZM34 84h132l14 27H20ZM63 54v30m74-30v30M26 112v9m148-9v9" />
      <rect x="40" y="27" width="29" height="25" rx="7" /><rect x="86" y="29" width="28" height="23" rx="7" /><rect x="132" y="27" width="29" height="25" rx="7" />
      <path d="m38 56 22 26m99-26-21 26M70 106l5-11m55 11-5-11" />
    </>}
  </svg>;
}

export function PhotoGuides() {
  const labels = ["Front of the car", "Front passenger-side angle", "Back of the car", "Driver’s seat and interior", "Rear seats"];
  return <details className="rounded-xl border border-border bg-band p-4" open>
    <summary className="cursor-pointer font-medium">Five suggested views</summary>
    <p className="mt-2 text-sm text-muted">Use daylight, a clean lens and a steady camera. These views are suggestions; you can upload fewer photos.</p>
    <ol className="mt-4 grid grid-cols-2 gap-3 xl:grid-cols-3">
      {labels.map((label, index) => <li key={label} className="rounded-xl bg-card p-3">
        <CarGuide view={index + 1} label={`Drawing: ${label}`} />
        <p className="mt-2 text-sm font-medium">{index + 1}. {label}</p>
      </li>)}
    </ol>
  </details>;
}
