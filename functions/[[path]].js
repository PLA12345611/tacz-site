import { handleRequest } from "../worker/core.js";

export async function onRequest(context) {
  return handleRequest(context.request, context.env, {
    waitUntil: (p) => context.waitUntil(p),
  });
}
