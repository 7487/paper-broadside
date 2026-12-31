import { cases, base } from "../lib";
import { progressRows, progressFeed } from "../progress.mjs";

export function GET({ site }) {
  return new Response(progressFeed(progressRows(cases), new URL(base, site)), {
    headers: { "Content-Type": "application/rss+xml; charset=utf-8" },
  });
}
