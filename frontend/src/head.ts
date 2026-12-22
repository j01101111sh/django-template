/**
 * Runs in <head> before the page is drawn, so nothing flashes or moves.
 *
 * It applies the visitor's saved theme and marks the document as scripted, which
 * templates style with Tailwind's `in-[.js]:` variant. It is loaded as an
 * ordinary blocking script, so it cannot import or export anything.
 */
{
  const root = document.documentElement;
  root.classList.add("js");

  try {
    const theme = localStorage.getItem("theme");
    if (theme === "light" || theme === "dark") {
      root.dataset["theme"] = theme;
    }
  } catch {
    // Storage is blocked. The page follows the system theme.
  }
}
