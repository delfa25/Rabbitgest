import { useEffect, useState } from "react";
import { apiFetchBlob } from "../api/client";

export function LapinPhoto({
  lapinId,
  hasPhoto,
  version,
  size = 120,
}: {
  lapinId: string;
  hasPhoto: boolean;
  version: string | null;
  size?: number;
}) {
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!hasPhoto) {
      setUrl(null);
      return;
    }
    let active = true;
    let objectUrl: string | null = null;

    apiFetchBlob(`/api/lapins/${lapinId}/photo`)
      .then((blob) => {
        if (!active) return;
        objectUrl = URL.createObjectURL(blob);
        setUrl(objectUrl);
      })
      .catch(() => {
        if (active) setUrl(null);
      });

    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [lapinId, hasPhoto, version]);

  if (!hasPhoto || !url) {
    return (
      <div
        className="grid shrink-0 place-items-center rounded-xl border border-beige-soft bg-beige-cream text-fauve-dark"
        style={{ width: size, height: size, fontSize: size * 0.42 }}
      >
        🐇
      </div>
    );
  }

  return (
    <img
      src={url}
      alt="Photo du lapin"
      className="shrink-0 rounded-xl border border-beige-soft object-cover shadow-sm"
      style={{ width: size, height: size }}
    />
  );
}
