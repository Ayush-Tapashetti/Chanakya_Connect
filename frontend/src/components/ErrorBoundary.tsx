import { Component } from "react";
import type { ErrorInfo, ReactNode } from "react";

import { Button } from "./ui/Button";

interface State { error: Error | null }

/** Last line of defence: a crash in one page shows a message instead of a blank screen. */
export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  override state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  override componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("UI error:", error, info.componentStack);
  }

  override render(): ReactNode {
    if (!this.state.error) return this.props.children;
    return (
      <div role="alert" className="rounded-card border border-danger/30 bg-danger-soft p-6">
        <h2 className="text-lg font-semibold text-danger">This page crashed</h2>
        <p className="mt-1 text-sm">Your data is safe. Reload the page, or go back and try again.</p>
        <Button className="mt-4" onClick={() => this.setState({ error: null })}>Reload this page</Button>
      </div>
    );
  }
}
