import { data, repo } from "../lib";
export const GET = () =>
  Response.json({
    version: 1,
    license: repo + "/blob/main/DATA-LICENSE.md",
    ...data,
  });
