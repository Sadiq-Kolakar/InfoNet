import { useEffect, useRef, useState } from "react";

export type Resource<T> = {
  data: T | null;
  error: unknown;
  loading: boolean;
  retry: () => void;
};

export function useResource<T>(
  loader: (signal: AbortSignal) => Promise<T>,
  key: string,
  enabled = true,
): Resource<T> {
  const [revision, setRevision] = useState(0);
  const requestKey = `${key}:${revision}`;
  const [snapshot, setSnapshot] = useState<{
    key: string;
    data: T | null;
    error: unknown;
  }>({ key: "", data: null, error: null });
  const loaderRef = useRef(loader);

  useEffect(() => {
    loaderRef.current = loader;
  }, [loader]);

  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    loaderRef
      .current(controller.signal)
      .then((value) => {
        if (!controller.signal.aborted) {
          setSnapshot({ key: requestKey, data: value, error: null });
        }
      })
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setSnapshot({ key: requestKey, data: null, error: reason });
        }
      });
    return () => controller.abort();
  }, [requestKey, enabled]);

  const current = snapshot.key === requestKey;
  return {
    data: enabled && current ? snapshot.data : null,
    error: enabled && current ? snapshot.error : null,
    loading: enabled && !current,
    retry: () => setRevision((value) => value + 1),
  };
}
