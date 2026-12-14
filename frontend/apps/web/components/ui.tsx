import type { ButtonHTMLAttributes, HTMLAttributes, InputHTMLAttributes, SelectHTMLAttributes, Ref } from "react";

export function Button({ variant = "primary", className = "", type = "button", ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "quiet"; ref?: Ref<HTMLButtonElement> }
) {
  return <button type={type} className={`button button-${variant} ${className}`} {...props} />;
}

export function SelectField({ label, error, id, children, ...props }:
  SelectHTMLAttributes<HTMLSelectElement> & { id: string; label: string; error?: string }
) {
  return <div className="grid gap-2">
    <label htmlFor={id} className="text-sm font-medium">{label}</label>
    <select id={id} className="text-field" aria-invalid={error ? true : undefined} aria-describedby={error ? `${id}-error` : undefined} {...props}>{children}</select>
    {error && <p id={`${id}-error`} className="text-sm text-error">{error}</p>}
  </div>;
}

export function Card({ className = "", compact = false, ...props }: HTMLAttributes<HTMLDivElement> & { compact?: boolean }) {
  return <div className={`rounded-card bg-card ${compact ? "p-4 sm:p-5" : "p-6 sm:p-8"} ${className}`} {...props} />;
}

export function TextField({ label, hint, error, id, className = "", ...props }:
  InputHTMLAttributes<HTMLInputElement> & { id: string; label: string; hint?: string; error?: string }
) {
  const descriptionId = hint || error ? `${id}-description` : undefined;
  return (
    <div className="grid gap-2">
      <label htmlFor={id} className="text-sm font-medium">{label}</label>
      <input id={id} className={`text-field ${className}`} aria-invalid={error ? true : undefined}
        aria-describedby={descriptionId} {...props} />
      {descriptionId && <p id={descriptionId} className={`text-sm ${error ? "text-error" : "text-muted"}`}>
        {error || hint}
      </p>}
    </div>
  );
}
