import { useEffect, useRef, useState } from "react";

import { toast } from "../components/Toast";

const ASKED_KEY = "parcourse-asked-the-provider";

/** Call just before leaving for the provider. Keeps the query, so a video
 * handed over by the extension is still there on the way back. */
export function leavingForProvider() {
  sessionStorage.setItem(ASKED_KEY, window.location.search);
}

export function useOidcCallback(signIn: (token: string) => Promise<void>): boolean {
  const [fragment] = useState(() => window.location.hash.slice(1));
  const [running, setRunning] = useState(fragment.length > 0);
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;

    const params = new URLSearchParams(fragment);
    const token = params.get("token");
    const error = params.get("error");
    // Only from a sign-in this tab asked for, or any link carrying a token would sign its reader in as somebody else.
    const asked = sessionStorage.getItem(ASKED_KEY);
    if ((!token && !error) || asked === null || window.location.pathname !== "/auth/callback") {
      setRunning(false);
      return;
    }

    sessionStorage.removeItem(ASKED_KEY);
    window.history.replaceState(null, "", `/${asked}`);
    if (error) {
      toast(error, "error");
      setRunning(false);
      return;
    }

    signIn(token!)
      .catch(() => toast("That sign-in could not be completed. Please try again.", "error"))
      .finally(() => setRunning(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return running;
}
