import { cn } from "@/lib/utils";

/** Official Toto & Mimi logo (same artwork as the YouTube channel). */
export function BrandLogo({ className }: { className?: string }) {
  return (
    <img
      src="/brand/toto-mimi-logo.webp"
      alt="Toto & Mimi — Fun Learning Songs"
      width={512}
      height={512}
      className={cn("rounded-2xl object-cover shadow-md", className)}
    />
  );
}
