/**
 * Opens a whole page that arrives where htmx expected part of one.
 *
 * A partial request can be answered with the login page, after a session ends,
 * or with an error page. Without this, htmx would put that page inside the
 * region it was updating.
 */

/** Starts watching htmx responses. */
export function initFullPageResponses(): void {
  document.addEventListener("htmx:after:request", (event) => {
    const { request, response, target, text } = event.detail.ctx;
    if (!response || target === document.body || !/^\s*<!doctype html/i.test(text ?? "")) {
      return;
    }
    // An unredirected POST has no address that shows the same page again.
    if (request.method.toUpperCase() === "GET" || response.raw.redirected) {
      event.preventDefault();
      window.location.assign(response.raw.url);
    }
  });
}
