import { useEffect, useState } from "react";

const KEY = "planner-access-key";
export const accessKey = () => { try { return localStorage.getItem(KEY) ?? ""; } catch { return ""; } };
export const saveAccessKey = (v) => { try { v ? localStorage.setItem(KEY, v) : localStorage.removeItem(KEY); } catch { /* storage blocked */ } };

export async function request(path, options = {}) {
  const headers = { ...options.headers, ...(accessKey() && { "X-Access-Key": accessKey() }) };
  const res = await fetch(`/api/${path}`, { ...options, headers });
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = body?.detail;
    throw new Error(typeof detail === "string" ? detail : `Request failed (${res.status}). Is the API running?`);
  }
  return body;
}

export const post = (path, body) =>
  request(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

/** GET with a cancel guard, so a slow earlier response never overwrites a newer one. */
/** Change `version` to load the same path again, for example after saving something. */
export function useApi(path, version = 0) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  useEffect(() => {
    let live = true;
    setState((s) => ({ ...s, loading: true, error: null }));
    request(path)
      .then((data) => live && setState({ data, error: null, loading: false }))
      .catch((e) => live && setState({ data: null, error: e.message, loading: false }));
    return () => { live = false; };
  }, [path, version]);
  return state;
}
