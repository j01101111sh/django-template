/**
 * Dismiss buttons for the toasts in templates/ui/toast.html.
 *
 * One listener on the document handles every toast, including ones added later.
 */

/** Starts listening for dismiss clicks. */
export function initToasts(): void {
  document.addEventListener("click", (event) => {
    if (event.target instanceof Element) {
      event.target.closest("[data-toast-dismiss]")?.closest("[data-toast]")?.remove();
    }
  });
}
