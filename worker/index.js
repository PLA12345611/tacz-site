import { handleRequest } from "./core.js";

export default {
  async fetch(request, env, ctx) {
    return handleRequest(request, env, ctx);
  },
};
