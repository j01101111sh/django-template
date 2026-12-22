/**
 * The dark mode button in the header.
 *
 * The page follows the system theme until the visitor picks one. The choice is
 * kept in localStorage and applied to later pages by head.ts.
 */

const systemDark = window.matchMedia("(prefers-color-scheme: dark)");

/** Returns whether the page is dark now, by choice or by system setting. */
function isDark(): boolean {
  const chosen = document.documentElement.dataset["theme"];
  return chosen === undefined ? systemDark.matches : chosen === "dark";
}

/** Switches to the other theme and remembers it. */
function toggleTheme(): void {
  const theme = isDark() ? "light" : "dark";
  document.documentElement.dataset["theme"] = theme;
  try {
    localStorage.setItem("theme", theme);
  } catch {
    // Storage is blocked, so the choice lasts for this page only.
  }
}

/** Connects the theme button and keeps its pressed state right. */
export function initThemeToggle(): void {
  const button = document.getElementById("theme-toggle");
  if (!button) {
    return;
  }
  const showState = (): void => {
    button.setAttribute("aria-pressed", String(isDark()));
  };
  button.addEventListener("click", () => {
    toggleTheme();
    showState();
  });
  systemDark.addEventListener("change", showState);
  showState();
}
