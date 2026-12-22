/** Main entry point, loaded as a module on every page. */

import "htmx.org";

import { initFullPageResponses } from "./full-page.ts";
import { initThemeToggle } from "./theme.ts";
import { initToasts } from "./toasts.ts";

initFullPageResponses();
initThemeToggle();
initToasts();
