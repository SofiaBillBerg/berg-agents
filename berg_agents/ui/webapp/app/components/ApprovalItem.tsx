import type { PendingApproval } from "@/harness";

import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

/**
 * One paused tool call inside an approval batch. Each item gets its
 * own `approve` / `reject` / `edit` controls so the user can approve one,
 * reject another, and edit the next. Decided items stay visible with a
 * badge + undo until the batch resumes.
 *
 * Extracted from App.tsx so the same card can be reused by any
 * approval surface (chat batch today; orchestrator gate later).
 *
 * Every control here is deliberately ungated by streaming state: this
 * card only exists when the run is PARKED on a gate, and answering is
 * the only way it moves on. The SDK still reports `streaming` then
 * (its transport stays open waiting for the answer), and gating on it
 * left a parked run with a visibly muted, unclickable card.
 *
 * The card is bounded by the VIEWPORT, not by its content: the arguments
 * of a write or a long command are kilobytes, and an unbounded `<pre>`
 * grew the card down the page until the buttons were off the bottom of
 * the screen — a parked run the user could see but not answer. So the
 * body scrolls, the footer does not, and long bodies collapse to one
 * line so a batch of them stays readable.
 */
export function ApprovalItem({
  approval,
  onApprove,
  onReject,
  onEdit,
  onRevert}: {
  approval: PendingApproval;
  onApprove: (id: string) => void;
  onReject: (id: string) => void;
  onEdit: (id: string, args: unknown) => void;
  onRevert: (id: string) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(approval.args);
  // Collapsed by default when the body is big enough to matter: a card
  // that opens on a wall of JSON hides the batch behind it.
  const [collapsed, setCollapsed] = useState(() => approval.args.length > 600);

  const saveEdit = () => {
    let parsed: unknown = draft;
    try {
      parsed = JSON.parse(draft);
    } catch {
      // Not JSON - pass the raw text through as the edited args.
    }
    onEdit(approval.id, parsed);
    setEditing(false);
  };

  const body = (
    <>
      {editing ? (
        <Textarea
          aria-label={`Edit arguments for ${approval.toolName}`}
          className="min-h-20 w-full bg-muted/50 font-mono text-xs"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
        />
      ) : (
        approval.args && (
          <pre className="overflow-auto rounded bg-muted/50 p-2 font-mono text-xs whitespace-pre-wrap">
            {approval.args}
          </pre>
        )
      )}
    </>
  );

  return (
    <div className="flex max-h-[70vh] flex-col gap-1 overflow-hidden rounded-md border border-border p-1.5">
      <div className="flex shrink-0 items-center gap-1.5 font-mono text-xs">
        <span>🔧 {approval.toolName}</span>
        {approval.decided ? (
          <Badge variant={approval.reason ? "destructive" : "secondary"}>
            {approval.reason ? "❌ Rejected" : "✅ Approved"}
          </Badge>
        ) : (
          <Badge variant="outline">⏳ Pending</Badge>
        )}
        {/* The collapse control, on the same row as the tool it
            collapses: a card the user can shrink without giving up the
            buttons. */}
        <Button
          aria-expanded={!collapsed}
          aria-label={collapsed ? "Expand arguments" : "Collapse arguments"}
          className="ml-auto"
          size="xs"
          variant="ghost"
          onPress={() => setCollapsed((c) => !c)}
        >
          {collapsed ? "▾ Expand" : "▴ Collapse"}
        </Button>
      </div>

      {approval.reason && (
        <div className="shrink-0 text-[10px] text-muted-foreground">
          Reason: {approval.reason}
        </div>
      )}

      {/* The body is the only part that scrolls, and it is capped against
          the viewport rather than allowed to grow the card. */}
      {!collapsed && (
        <div className="no-scrollbar max-h-[40vh] min-h-0 overflow-y-auto px-0.5">
          {body}
        </div>
      )}

      {/* The footer never scrolls: answering the gate must never require
          scrolling to reach the buttons. */}
      <div className="shrink-0">
        {editing ? (
          <div className="flex gap-1.5">
            <Button size="sm" variant="default" onPress={saveEdit}>
              💾 Save args
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onPress={() => {
                setDraft(approval.args);
                setEditing(false);
              }}
            >
              Cancel
            </Button>
          </div>
        ) : approval.decided ? (
          <div className="flex gap-1.5">
            <Button
              size="sm"
              variant="secondary"
              onPress={() => onRevert(approval.id)}
            >
              ↩️ Undo decision
            </Button>
          </div>
        ) : (
          <div className="flex flex-wrap gap-1.5">
            <Button
              size="sm"
              variant="secondary"
              onPress={() => onApprove(approval.id)}
            >
              ✅ Approve
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onPress={() => onReject(approval.id)}
            >
              ❌ Reject
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onPress={() => setEditing(true)}
            >
              ✏️ Edit args
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}

export default ApprovalItem;
