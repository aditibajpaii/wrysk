import { useRouteError } from "react-router";
import { ButtonLink } from "./button";
import { Notice } from "./notice";
import { Page } from "./page";

export function explain(error: unknown): string {
  if (error instanceof TypeError) {
    return "The WRYSK server does not answer. Start it with: uv run wrysk serve";
  }
  if (typeof error === "object" && error !== null && "detail" in error) {
    return typeof error.detail === "string" ? error.detail : "The server rejected these values.";
  }
  return "Reload the page to try again.";
}

export function Problem() {
  return (
    <Notice tone="error" title="This page could not be shown">
      {explain(useRouteError())}
    </Notice>
  );
}

export function NotFound() {
  return (
    <Page title="This page does not exist" lead="The address may be old or mistyped.">
      <ButtonLink to="/">Go to the results</ButtonLink>
    </Page>
  );
}
