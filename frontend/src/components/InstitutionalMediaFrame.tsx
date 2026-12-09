import { useState } from "react";

export interface MediaSlot {
  id: string;
  src?: string;
  alt: string;
  caption: string;
  aspect?: "16/9" | "4/3" | "3/2";
}

export function InstitutionalMediaFrame({
  src,
  alt,
  caption,
  aspect = "16/9",
}: Omit<MediaSlot, "id">) {
  const [failed, setFailed] = useState(false);
  const showImage = Boolean(src) && !failed;

  return (
    <figure className="media-frame">
      <div
        className="media-viewport"
        style={{ aspectRatio: aspect }}
      >
        {showImage ? (
          <img
            src={src}
            alt={alt}
            loading="lazy"
            onError={() => setFailed(true)}
          />
        ) : (
          <div className="media-plate" role="img" aria-label={alt}>
            <svg
              className="media-plate-crest"
              viewBox="0 0 120 80"
              aria-hidden="true"
              fill="none"
            >
              <rect
                x="10"
                y="10"
                width="100"
                height="60"
                stroke="currentColor"
                strokeWidth="1"
                strokeDasharray="3 3"
              />
              <path
                d="M28 54 L60 24 L92 54"
                stroke="currentColor"
                strokeWidth="1.25"
              />
              <circle
                cx="60"
                cy="42"
                r="7"
                stroke="currentColor"
                strokeWidth="1.25"
              />
            </svg>
            <span className="media-plate-label">{alt}</span>
          </div>
        )}
      </div>
      <figcaption className="media-caption">{caption}</figcaption>
    </figure>
  );
}
