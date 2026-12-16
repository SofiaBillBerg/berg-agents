/*
 * Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
 * The system follows a harness-based execution model with multiple specialized agents working together.
 *
 * Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
 *
 * This program is free software: you can redistribute it and/or modify
 *
 * it under the terms of the GNU Affero General Public License as
 * published by the Free Software Foundation, either version 3 of the
 * License, or (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU Affero General Public License for more details.
 *
 * You should have received a copy of the GNU Affero General Public License
 * along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.
 */
/*
 * Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
 * The system follows a harness-based execution model with multiple specialized agents working together.
 *
 * Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
 *
 * This program is free software: you can redistribute it and/or modify
 *
 * it under the terms of the GNU Affero General Public License as
 * published by the Free Software Foundation, either version 3 of the
 * License, or (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU Affero General Public License for more details.
 *
 * You should have received a copy of the GNU Affero General Public License
 * along with this program.  If not, see <https://gnu.org>.
 */
"use client";

import type { FailureNotice } from "@/harness";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogFooter,
  DialogHeader,
  DialogTitle} from "@/components/ui/dialog";

export function FailureDialog({
  failure,
  onDismiss,
  onRetry}: {
  failure: FailureNotice | null;
  onDismiss: () => void;
  /** Retry the last user text (shown for send-kind failures only). */
  onRetry?: () => void;
}) {
  const copyDetail = () => {
    if (!failure) return;
    const text = failure.detail;
    // A selection is the fallback that always works: when the clipboard
    // is unavailable the user can still select and copy, which is why
    // the text is in a focusable, selectable block rather than an image.
    if (navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(text).catch(() => {
        window.getSelection()?.removeAllRanges();
      });
      return;
    }
    try {
      const area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      document.body.removeChild(area);
    } catch {
      // Nothing left to try: the text stays on screen and selectable.
    }
  };

  return (
    <Dialog
      aria-label="Failure details"
      isOpen={failure != null}
      // Not modal: see the shared Dialog's `trapFocus` prop. A modal
      // notice put aria-hidden on the page, which turned the focused
      // header button into a hidden focus target ("Blocked aria-hidden
      // on an element because its descendant retained focus") and made
      // the transcript - the thing the failure is ABOUT - unreachable
      // until dismissal.
      trapFocus={false}
      onOpenChange={(open) => {
        if (!open) onDismiss();
      }}
    >
      {/* ONE dialog: this used to nest a second Dialog inside the first,
          which clipped the frame, cut the reason off mid-word, and let a
          click on a button fall through to the outer dialog's close -
          so Copy read as "dismiss" and the reason was unreachable.
          The reason is a developer's message and can be long, so the
          body scrolls inside a bounded height instead of being cut. */}
      <DialogHeader>
        <DialogTitle
          className={
            failure?.kind === "recovery" ? "" : "text-(--berg-status-error)"
          }
        >
          {failure?.kind === "recovery" ? "🛠 " : "❌ "}
          {failure?.kind === "run"
            ? "This turn failed"
            : failure?.kind === "recovery"
              ? "Recovered automatically"
              : "Send failed"}
        </DialogTitle>
      </DialogHeader>

      {/* A server error names a model call, a file path or a request id -
          all of which must survive being read, so pre-wrap and a
          scrollable box rather than a clipped paragraph. */}
      <div className="max-h-[40vh] overflow-y-auto rounded-md border border-border bg-muted/40 p-3">
        <pre className="text-sm whitespace-pre-wrap break-words font-mono">
          {failure?.detail}
        </pre>
      </div>
      {failure?.hint && (
        <p className="text-sm text-muted-foreground">{failure.hint}</p>
      )}

      <DialogFooter>
        <Button variant="secondary" onPress={copyDetail}>
          Copy error
        </Button>
        {failure?.kind === "send" && onRetry && (
          <Button variant="secondary" onPress={onRetry}>
            ↻ Retry last
          </Button>
        )}
        <Button onPress={onDismiss}>Got it</Button>
      </DialogFooter>
    </Dialog>
  );
}

export default FailureDialog;
