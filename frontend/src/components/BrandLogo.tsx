import Link from "next/link";

export const BRAND_NAME = "opengradeloop";

export default function BrandLogo({ markClassName = "" }: { markClassName?: string }) {
  return (
    <Link href="/" className="flex items-center gap-2.5">
      <BrandMark className={markClassName} />
      <span className="text-lg font-bold tracking-tight">
        opengrade<span className="text-primary">loop</span>
      </span>
    </Link>
  );
}

function BrandMark({ className = "" }: { className?: string }) {
  return (
    <svg width="28" height="28" viewBox="0 0 256 256" fill="none" aria-hidden="true" className={className}>
      <path
        d="M 191,65 A 90,90 0 0,1 65,191 A 90,90 0 0,1 191,191"
        stroke="currentColor"
        strokeWidth="24"
        strokeLinecap="round"
      />
      <path d="M 191,191 L 175,175 L 191,175 Z" fill="currentColor" />
    </svg>
  );
}
