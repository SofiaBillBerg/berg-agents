"use client";

import type { SurfaceProps } from "@/app/surfaces/types";

import React, { useEffect, useState } from "react";
import { ChevronDown } from "lucide-react";
import { Streamdown } from "streamdown";
import useSWR from "swr";

import { apiFetch } from "@/envConfig";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { FieldSet } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

export interface TodoSubtask {
  index: number;
  text: string;
  done: boolean;
}

export interface TodoItem {
  id: string;
  title: string;
  status: string;
  description?: string;
  subtasks?: TodoSubtask[];
  file: string;
}

type TodoFilter = "all" | "open" | "done";

async function callTool(
  tool: string,
  args: Record<string, unknown> = {},
): Promise<unknown> {
  // The plan store's own endpoint (see berg_agents/ui/route_handlers/plans.py).
  const resp = await apiFetch(`/api/plans/tools/${tool}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(args)});
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(
      typeof data?.detail === "string" ? data.detail : `HTTP ${resp.status}`,
    );
  }
  // The endpoint returns the tool's value unchanged, so list_todo_items
  // arrives as a structured array rather than a string of one.
  return data.result;
}

function parseTodoItems(listResult: unknown): TodoItem[] {
  // list_todo_items answers with a list; the JSON-string branch covers a
  // text-form answer without stringifying structured results.
  if (Array.isArray(listResult)) return listResult as TodoItem[];
  if (typeof listResult !== "string") return [];
  const start = listResult.indexOf("[");
  if (start < 0) return [];
  try {
    const parsed: unknown = JSON.parse(listResult.slice(start));
    if (!Array.isArray(parsed)) return [];
    return parsed as TodoItem[];
  } catch {
    return [];
  }
}

const STATUS_META: Record<string, { label: string; icon: string }> = {
  todo: { label: "Todo", icon: "📝" },
  in_progress: { label: "Doing", icon: "🔄" },
  done: { label: "Done", icon: "✅" }};

export function TodoSurface({
  view,
  refreshKey,
  onCount,
  onToggleView,
  onClose,
  className,
  style}: SurfaceProps) {
  // One reader for the list: SWR owns the fetch, the refreshKey and
  // focus do the revalidating. The 15s poll used to exist before the
  // tool-call refresh wiring; agent edits land through refreshKey,
  // so the timer only burned requests.
  const {
    data,
    error: loadError,
    isLoading,
    mutate} = useSWR(
    ["plan-todos", refreshKey],
    async () => parseTodoItems(await callTool("list_todo_items")),
    { revalidateOnFocus: true, keepPreviousData: true },
  );
  const todos = data ?? [];
  const [filter, setFilter] = useState<TodoFilter>("all");
  /** A failed action (create, rename, …); a read failure comes from SWR. */
  const [actionError, setActionError] = useState<string | null>(null);
  const error = actionError ?? (loadError ? String(loadError) : null);
  const loading = isLoading;
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [creating, setCreating] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [subDrafts, setSubDrafts] = useState<Record<string, string>>({});
  const [subRenameText, setSubRenameText] = useState("");
  const [renamingSub, setRenamingSub] = useState<string | null>(null);
  const [renamingTodo, setRenamingTodo] = useState<string | null>(null);
  const [todoTitleDraft, setTodoTitleDraft] = useState("");
  const [todoDescDraft, setTodoDescDraft] = useState("");
  /** Todos whose subtask list is folded, by todo id. */
  const [collapsedTodos, setCollapsedTodos] = useState<Set<string>>(
    () => new Set(),
  );
  const toggleSubtasks = (id: string) => {
    setCollapsedTodos((previous) => {
      const next = new Set(previous);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const openCount = todos.filter((t) => t.status !== "done").length;
  useEffect(() => {
    onCount?.(openCount);
  }, [openCount, onCount]);

  const visible = todos.filter((t) => {
    if (filter === "open") return t.status !== "done";
    if (filter === "done") return t.status === "done";
    return true;
  });

  const createTodo = async () => {
    const trimmed = title.trim();
    if (!trimmed || creating) return;
    setCreating(true);
    try {
      await callTool("create_todo", {
        title: trimmed,
        description});
      setTitle("");
      setDescription("");
      await mutate();
    } catch (e) {
      setActionError(String(e));
    } finally {
      setCreating(false);
    }
  };

  const setStatus = async (todo: TodoItem, status: string) => {
    if (todo.status === status || busyId) return;
    setBusyId(todo.id);
    try {
      await callTool("update_todo", { todo_id: todo.id, status });
      await mutate();
    } catch (e) {
      setActionError(String(e));
    } finally {
      setBusyId(null);
    }
  };

  const deleteTodo = async (todo: TodoItem) => {
    if (busyId) return;
    setBusyId(todo.id);
    try {
      await callTool("delete_todo", { todo_id: todo.id });
      await mutate();
    } catch (e) {
      setActionError(String(e));
    } finally {
      setBusyId(null);
    }
  };

  const setSubtask = async (todo: TodoItem, index: number, done: boolean) => {
    if (busyId) return;
    setBusyId(`${todo.id}:sub${index}`);
    try {
      await callTool("set_subtask_done", {
        todo_id: todo.id,
        index,
        done});
      await mutate();
    } catch (e) {
      setActionError(String(e));
    } finally {
      setBusyId(null);
    }
  };

  const renameSubtask = async (todo: TodoItem, index: number) => {
    const text = subRenameText.trim();
    if (!text || busyId) return;
    setBusyId(`${todo.id}:sub${index}`);
    try {
      await callTool("rename_subtask", {
        todo_id: todo.id,
        index,
        text});
      setRenamingSub(null);
      await mutate();
    } catch (e) {
      setActionError(String(e));
    } finally {
      setBusyId(null);
    }
  };

  const startRenameTodo = (todo: TodoItem) => {
    setRenamingTodo(todo.id);
    setTodoTitleDraft(todo.title);
    setTodoDescDraft(todo.description ?? "");
  };

  const saveTodo = async (todo: TodoItem) => {
    const nextTitle = todoTitleDraft.trim();
    if (!nextTitle || busyId) return;
    setBusyId(todo.id);
    try {
      await callTool("update_todo", {
        todo_id: todo.id,
        title: nextTitle,
        description: todoDescDraft});
      setRenamingTodo(null);
      await mutate();
    } catch (e) {
      setActionError(String(e));
    } finally {
      setBusyId(null);
    }
  };

  const addSubtask = async (todo: TodoItem) => {
    const text = (subDrafts[todo.id] ?? "").trim();
    if (!text || busyId) return;
    setBusyId(`${todo.id}:add`);
    try {
      await callTool("add_subtask", { todo_id: todo.id, text });
      setSubDrafts((prev) => ({ ...prev, [todo.id]: "" }));
      await mutate();
    } catch (e) {
      setActionError(String(e));
    } finally {
      setBusyId(null);
    }
  };

  const deleteSubtask = async (todo: TodoItem, index: number) => {
    if (busyId) return;
    setBusyId(`${todo.id}:sub${index}`);
    try {
      await callTool("delete_subtask", { todo_id: todo.id, index });
      await mutate();
    } catch (e) {
      setActionError(String(e));
    } finally {
      setBusyId(null);
    }
  };

  return (
    /* In the drawer the surface IS the panel column: full height, its
       own header, and one scrolling body. As a card it would add a
       second frame inside the drawer's frame. */
    <div
      className={`flex min-h-0 flex-1 flex-col bg-popover ${className ?? ""}`}
      style={style}
    >
      <div className="flex shrink-0 flex-row items-center gap-1 border-b border-border px-2 py-1.5">
        <div className="min-w-0 flex-1">
          <h2 className="font-heading text-xs font-medium">
            📋 Collaborative Todos
          </h2>
          <p className="text-[11px] text-muted-foreground">
            {loading ? "Loading…" : `${openCount} open · ${todos.length} total`}
          </p>
        </div>
        {onToggleView && (
          <Button
            aria-label={
              view === "panel" ? "Expand to canvas" : "Shrink to panel"
            }
            size="xs"
            variant="ghost"
            onPress={onToggleView}
          >
            {view === "panel" ? "⛶" : "◫"}
          </Button>
        )}
        <Button
          aria-label="Refresh todos"
          size="icon-xs"
          variant="ghost"
          onPress={() => void mutate()}
        >
          ↻
        </Button>
        {onClose && (
          <Button
            aria-label="Close todos"
            size="icon-xs"
            variant="ghost"
            onPress={onClose}
          >
            ✕
          </Button>
        )}
      </div>

      <div className="flex min-h-0 flex-1 flex-col gap-1.5 overflow-y-auto p-2">
        {error && <p className="text-xs text-destructive">{error}</p>}

        <div className="flex gap-1">
          {(["all", "open", "done"] as TodoFilter[]).map((f) => (
            <Button
              key={f}
              aria-label={`Show ${f} todos`}
              size="xs"
              variant={filter === f ? "default" : "ghost"}
              onPress={() => setFilter(f)}
            >
              {f === "all" ? "All" : f === "open" ? "Open" : "Done"}
            </Button>
          ))}
        </div>

        {visible.length === 0 && !loading && !error && (
          <p className="text-xs text-muted-foreground">
            {todos.length === 0
              ? "No todos yet — create one below or ask the agent."
              : `Nothing ${filter === "all" ? "" : filter} here.`}
          </p>
        )}

        {visible.map((todo) => {
          const meta = STATUS_META[todo.status] ?? {
            label: todo.status,
            icon: "❓"};
          const subtasksOpen = !collapsedTodos.has(todo.id);
          return (
            <div
              key={todo.id}
              className="flex flex-col gap-1 rounded-md border border-border px-2 py-1.5"
            >
              <div className="flex items-center gap-1">
                <span className="flex-1 text-xs font-medium">{todo.title}</span>
                <Badge variant="secondary">
                  {meta.icon} {meta.label}
                </Badge>
                <Button
                  aria-label={`Delete ${todo.title}`}
                  isDisabled={busyId === todo.id}
                  size="icon-xs"
                  variant="ghost"
                  onPress={() => void deleteTodo(todo)}
                >
                  🗑
                </Button>
                <Button
                  aria-label={`Edit ${todo.title}`}
                  isDisabled={busyId === todo.id}
                  size="icon-xs"
                  variant="ghost"
                  onPress={() =>
                    renamingTodo === todo.id
                      ? setRenamingTodo(null)
                      : startRenameTodo(todo)
                  }
                >
                  ✏️
                </Button>
              </div>

              {renamingTodo === todo.id ? (
                <div className="flex flex-col gap-1.5">
                  <Input
                    aria-label="Todo title"
                    className="h-8 text-sm"
                    value={todoTitleDraft}
                    onChange={(e) => setTodoTitleDraft(e.target.value)}
                  />
                  <Textarea
                    aria-label="Todo description"
                    className="min-h-14 text-sm"
                    placeholder="Description"
                    rows={view === "canvas" ? 3 : 2}
                    value={todoDescDraft}
                    onChange={(e) => setTodoDescDraft(e.target.value)}
                  />
                  <div className="flex gap-1">
                    <Button
                      aria-label="Save todo"
                      isDisabled={!todoTitleDraft.trim()}
                      size="sm"
                      variant="default"
                      onPress={() => void saveTodo(todo)}
                    >
                      Save
                    </Button>
                    <Button
                      aria-label="Cancel todo edit"
                      size="sm"
                      variant="secondary"
                      onPress={() => setRenamingTodo(null)}
                    >
                      Cancel
                    </Button>
                  </div>
                </div>
              ) : (
                todo.description && (
                  <div
                    className={`prose prose-xs dark:prose-invert max-w-none text-xs text-muted-foreground [&>*:first-child]:mt-0 [&>*:last-child]:mb-0 ${view === "panel" ? "line-clamp-2" : ""}`}
                  >
                    <Streamdown>{todo.description}</Streamdown>
                  </div>
                )
              )}

              <FieldSet className="gap-1">
                <button
                  aria-expanded={subtasksOpen}
                  aria-label={`${subtasksOpen ? "Hide" : "Show"} subtasks for ${todo.title}`}
                  className="flex h-6 w-full items-center gap-1 rounded text-left text-[11px] text-muted-foreground hover:text-foreground"
                  type="button"
                  onClick={() => toggleSubtasks(todo.id)}
                >
                  <ChevronDown
                    className={`size-3 shrink-0 transition-transform ${subtasksOpen ? "" : "-rotate-90"}`}
                  />
                  Subtasks ({(todo.subtasks ?? []).filter((s) => s.done).length}
                  /{(todo.subtasks ?? []).length})
                </button>

                {subtasksOpen && (
                  <>
                    {(todo.subtasks ?? []).length === 0 && (
                      <p className="text-[11px] text-muted-foreground">
                        No subtasks — add one below.
                      </p>
                    )}

                    {(todo.subtasks ?? []).map((sub) => {
                      const rowBusy = busyId === `${todo.id}:sub${sub.index}`;
                      return (
                        <div
                          key={sub.index}
                          className="flex flex-col gap-1 py-0.5"
                        >
                          <div className="flex items-center gap-1.5">
                            <button
                              aria-label={`Subtask ${sub.text}`}
                              aria-pressed={sub.done}
                              className={`flex flex-1 items-center gap-1.5 rounded-md px-1 py-0.5 text-left ${
                                rowBusy
                                  ? "cursor-not-allowed opacity-60"
                                  : "cursor-pointer hover:bg-muted"
                              }`}
                              disabled={rowBusy}
                              type="button"
                              onClick={() =>
                                void setSubtask(todo, sub.index, !sub.done)
                              }
                            >
                              <span aria-hidden>{sub.done ? "☑" : "☐"}</span>
                              <div
                                className={`prose prose-xs dark:prose-invert min-w-0 flex-1 text-xs [&>*:first-child]:mt-0 [&>*:last-child]:mb-0 ${sub.done ? "line-through text-muted-foreground" : ""}`}
                              >
                                <Streamdown>{sub.text}</Streamdown>
                              </div>
                            </button>
                            <Button
                              aria-label={
                                renamingSub === `${todo.id}:${sub.index}`
                                  ? "Cancel rename"
                                  : `Edit subtask ${sub.text}`
                              }
                              isDisabled={rowBusy}
                              size="sm"
                              variant="secondary"
                              onPress={() => {
                                const key = `${todo.id}:${sub.index}`;
                                setRenamingSub((prev) =>
                                  prev === key ? null : key,
                                );
                                setSubRenameText(sub.text);
                              }}
                            >
                              ✏️
                            </Button>
                            <Button
                              aria-label={`Delete subtask ${sub.text}`}
                              isDisabled={rowBusy}
                              size="sm"
                              variant="secondary"
                              onPress={() =>
                                void deleteSubtask(todo, sub.index)
                              }
                            >
                              ✕
                            </Button>
                          </div>

                          {renamingSub === `${todo.id}:${sub.index}` && (
                            <div className="flex gap-1 pl-6">
                              <Input
                                aria-label="Subtask text"
                                className="h-7 min-w-0 flex-1 text-xs"
                                value={subRenameText}
                                onChange={(e) =>
                                  setSubRenameText(e.target.value)
                                }
                                onKeyDown={(e) => {
                                  if (e.key === "Enter") {
                                    void renameSubtask(todo, sub.index);
                                  }
                                  if (e.key === "Escape") setRenamingSub(null);
                                }}
                              />
                              <Button
                                aria-label="Save subtask text"
                                size="sm"
                                variant="default"
                                onPress={() =>
                                  void renameSubtask(todo, sub.index)
                                }
                              >
                                Save
                              </Button>
                            </div>
                          )}
                        </div>
                      );
                    })}

                    <div className="mt-1 flex gap-1">
                      <Input
                        aria-label={`New subtask for ${todo.title}`}
                        className="h-7 min-w-0 flex-1 text-xs"
                        id={`new-subtask-${todo.id}`}
                        name={`new-subtask-${todo.id}`}
                        placeholder="New subtask… (Enter to add)"
                        value={subDrafts[todo.id] ?? ""}
                        onChange={(e) =>
                          setSubDrafts((prev) => ({
                            ...prev,
                            [todo.id]: e.target.value}))
                        }
                        onKeyDown={(e) => {
                          if (e.key === "Enter") void addSubtask(todo);
                        }}
                      />
                      <Button
                        aria-label={`Add subtask to ${todo.title}`}
                        isDisabled={
                          !(subDrafts[todo.id] ?? "").trim() || busyId !== null
                        }
                        size="icon-xs"
                        variant="ghost"
                        onPress={() => void addSubtask(todo)}
                      >
                        ＋
                      </Button>
                    </div>
                  </>
                )}
              </FieldSet>

              <div className="flex gap-1">
                {Object.entries(STATUS_META).map(([status, m]) => (
                  <Button
                    key={status}
                    aria-label={`Mark ${todo.title} as ${m.label}`}
                    isDisabled={busyId === todo.id}
                    size="xs"
                    variant={todo.status === status ? "default" : "ghost"}
                    onPress={() => void setStatus(todo, status)}
                  >
                    {m.icon} {m.label}
                  </Button>
                ))}
              </div>
            </div>
          );
        })}

        <div className="mt-1 flex flex-col gap-1 border-t border-border pt-1.5">
          <Input
            aria-label="New todo title"
            className="h-7 text-xs"
            id="new-todo-title"
            name="new-todo-title"
            placeholder="New todo… (Enter to add)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") void createTodo();
            }}
          />
          <Textarea
            aria-label="New todo description"
            className="min-h-8 text-xs"
            id="new-todo-description"
            name="new-todo-description"
            placeholder="Description (optional)"
            rows={view === "canvas" ? 3 : 1}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <Button
            isDisabled={!title.trim() || creating}
            size="xs"
            variant="default"
            onPress={() => void createTodo()}
          >
            ＋ Add todo
          </Button>
        </div>
      </div>
    </div>
  );
}

export default TodoSurface;
