import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Clock3,
  MessageSquare,
  Plus,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import axios from "axios";

import api from "../lib/api";
import { useAuth } from "../context/AuthContext";
import type {
  Escalation,
  EscalationComment,
  EscalationPriority,
  EscalationStatus,
  EscalationUser,
} from "../types/escalation";

interface InvoiceOption {
  id: number;
  invoice_number: string | null;
  vendor_name: string | null;
  total_amount: number | string | null;
  currency: string;
}

interface InvoiceListResponse {
  total: number;
  invoices: InvoiceOption[];
}

const inputClass =
  "w-full rounded-lg border border-[#DED6C5] bg-white px-3 py-2 text-sm text-[#14243A] outline-none focus:border-[#C6A15B]";

const buttonClass =
  "inline-flex items-center justify-center gap-2 rounded-lg bg-[#14243A] px-4 py-2 text-sm font-semibold text-white transition hover:bg-[#203650] disabled:cursor-not-allowed disabled:opacity-50";

function formatDate(value: string) {
  return new Date(value).toLocaleString();
}

function getErrorMessage(error: unknown, fallback: string) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
  }
  return fallback;
}

function StatusBadge({ status }: { status: EscalationStatus }) {
  const styles: Record<EscalationStatus, string> = {
    open: "bg-amber-100 text-amber-800",
    in_progress: "bg-blue-100 text-blue-800",
    resolved: "bg-emerald-100 text-emerald-800",
  };

  const labels: Record<EscalationStatus, string> = {
    open: "Open",
    in_progress: "In Progress",
    resolved: "Resolved",
  };

  return (
    <span className={`rounded-full px-3 py-1 text-xs font-semibold ${styles[status]}`}>
      {labels[status]}
    </span>
  );
}

function PriorityBadge({ priority }: { priority: EscalationPriority }) {
  const styles: Record<EscalationPriority, string> = {
    low: "bg-slate-100 text-slate-700",
    medium: "bg-amber-100 text-amber-800",
    high: "bg-orange-100 text-orange-800",
    critical: "bg-red-100 text-red-800",
  };

  return (
    <span className={`rounded-full px-3 py-1 text-xs font-semibold uppercase ${styles[priority]}`}>
      {priority}
    </span>
  );
}

export default function Escalations() {
  const { user } = useAuth();
  const canWrite = user?.role === "admin" || user?.role === "finance_reviewer";

  const [escalations, setEscalations] = useState<Escalation[]>([]);
  const [invoices, setInvoices] = useState<InvoiceOption[]>([]);
  const [users, setUsers] = useState<EscalationUser[]>([]);
  const [selected, setSelected] = useState<Escalation | null>(null);
  const [comments, setComments] = useState<EscalationComment[]>([]);

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [success, setSuccess] = useState("");

  const [showCreate, setShowCreate] = useState(false);
  const [invoiceId, setInvoiceId] = useState("");
  const [reason, setReason] = useState("");
  const [priority, setPriority] = useState<EscalationPriority>("medium");
  const [initialAssignee, setInitialAssignee] = useState("");

  const [commentText, setCommentText] = useState("");
  const [resolutionNotes, setResolutionNotes] = useState("");
  const [assigneeId, setAssigneeId] = useState("");
  const [saving, setSaving] = useState(false);

  const loadEscalations = useCallback(async () => {
    try {
      setLoading(true);
      setError("");
      const response = await api.get<Escalation[]>("/api/v1/escalations/", {
        params: { skip: 0, limit: 100 },
      });
      setEscalations(response.data);
    } catch (err) {
      setError(getErrorMessage(err, "Unable to load escalations."));
    } finally {
      setLoading(false);
    }
  }, []);

  const loadSupportingData = useCallback(async () => {
    try {
      const invoiceResponse = await api.get<InvoiceListResponse>(
        "/api/v1/invoices/",
        { params: { skip: 0, limit: 100 } },
      );
      setInvoices(invoiceResponse.data.invoices);
    } catch {
      setActionError("Unable to load invoice options.");
    }

        if (canWrite) {
      try {
        const userResponse = await api.get<EscalationUser[]>(
          "/api/v1/escalations/assignees",
        );
        setUsers(userResponse.data);
      } catch {
        setActionError("Unable to load eligible reviewers.");
      }
    }
  }, [canWrite]);

  useEffect(() => {
    void loadEscalations();
    void loadSupportingData();
  }, [loadEscalations, loadSupportingData]);

  const loadDetails = useCallback(async (escalationId: number) => {
    try {
      setDetailLoading(true);
      setActionError("");
      const [detailResponse, commentsResponse] = await Promise.all([
        api.get<Escalation>(`/api/v1/escalations/${escalationId}`),
        api.get<EscalationComment[]>(
          `/api/v1/escalations/${escalationId}/comments`,
        ),
      ]);
      setSelected(detailResponse.data);
      setComments(commentsResponse.data);
      setAssigneeId(
        detailResponse.data.assigned_to_user_id?.toString() || "",
      );
      setResolutionNotes("");
    } catch (err) {
      setActionError(getErrorMessage(err, "Unable to load escalation details."));
    } finally {
      setDetailLoading(false);
    }
  }, []);


  const counts = useMemo(
    () => ({
      open: escalations.filter((item) => item.status === "open").length,
      inProgress: escalations.filter((item) => item.status === "in_progress").length,
      resolved: escalations.filter((item) => item.status === "resolved").length,
    }),
    [escalations],
  );

  async function createEscalation(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!invoiceId || reason.trim().length < 5) return;

    try {
      setSaving(true);
      setActionError("");
      setSuccess("");

      const payload: {
        invoice_id: number;
        reason: string;
        priority: EscalationPriority;
        assigned_to_user_id?: number;
      } = {
        invoice_id: Number(invoiceId),
        reason: reason.trim(),
        priority,
      };

      if (initialAssignee) {
        payload.assigned_to_user_id = Number(initialAssignee);
      }

      const response = await api.post<Escalation>(
        "/api/v1/escalations/",
        payload,
      );

      setShowCreate(false);
      setInvoiceId("");
      setReason("");
      setPriority("medium");
      setInitialAssignee("");
      setSuccess(`Escalation #${response.data.id} created.`);
      await loadEscalations();
      await loadDetails(response.data.id);
    } catch (err) {
      setActionError(getErrorMessage(err, "Unable to create escalation."));
    } finally {
      setSaving(false);
    }
  }

  async function updateStatus(nextStatus: EscalationStatus) {
    if (!selected) return;

    if (nextStatus === "resolved" && !resolutionNotes.trim()) {
      setActionError("Resolution notes are required before resolving.");
      return;
    }

    try {
      setSaving(true);
      setActionError("");
      setSuccess("");

      await api.patch(`/api/v1/escalations/${selected.id}/status`, {
        status: nextStatus,
        resolution_notes:
          nextStatus === "resolved" ? resolutionNotes.trim() : null,
      });

      setSuccess(`Escalation #${selected.id} status updated.`);
      await loadDetails(selected.id);
      await loadEscalations();
    } catch (err) {
      setActionError(getErrorMessage(err, "Unable to update escalation status."));
    } finally {
      setSaving(false);
    }
  }

  async function addComment(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected || !commentText.trim()) return;

    try {
      setSaving(true);
      setActionError("");
      await api.post(
        `/api/v1/escalations/${selected.id}/comments`,
        { comment: commentText.trim() },
      );
      setCommentText("");
      setSuccess("Comment added.");
      await loadDetails(selected.id);
      await loadEscalations();
    } catch (err) {
      setActionError(getErrorMessage(err, "Unable to add comment."));
    } finally {
      setSaving(false);
    }
  }

  async function assignReviewer() {
    if (!selected || !assigneeId) return;

    try {
      setSaving(true);
      setActionError("");
      await api.patch(`/api/v1/escalations/${selected.id}/assign`, {
        assigned_to_user_id: Number(assigneeId),
      });
      setSuccess("Reviewer assignment updated.");
      await loadDetails(selected.id);
      await loadEscalations();
    } catch (err) {
      setActionError(getErrorMessage(err, "Unable to assign reviewer."));
    } finally {
      setSaving(false);
    }
  }

  function invoiceLabel(invoice: InvoiceOption) {
    const number = invoice.invoice_number || `INV-${invoice.id}`;
    const vendor = invoice.vendor_name || "Unknown vendor";
    return `${number} — ${vendor}`;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <ShieldAlert className="text-[#C6A15B]" size={25} />
            <h2 className="text-2xl font-bold text-[#14243A]">
              Escalation Management
            </h2>
          </div>
          <p className="mt-1 text-sm text-[#596477]">
            Track invoice issues, coordinate reviewers, and record human resolutions.
          </p>
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => {
              void loadEscalations();
              void loadSupportingData();
              if (selected) void loadDetails(selected.id);
            }}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg border border-[#DED6C5] bg-[#FFFEFA] px-4 py-2 text-sm font-semibold text-[#14243A] hover:bg-[#F8F5EC] disabled:opacity-50"
          >
            <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
          {canWrite && (
            <button
              type="button"
              onClick={() => {
                setShowCreate((value) => !value);
                setActionError("");
              }}
              className={buttonClass}
            >
              <Plus size={16} />
              New Escalation
            </button>
          )}
        </div>
      </div>

      {success && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
          {success}
        </div>
      )}

      {actionError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {actionError}
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5">
          <div className="flex items-center justify-between">
            <p className="text-sm text-[#596477]">Open</p>
            <AlertCircle className="text-amber-600" size={20} />
          </div>
          <p className="mt-2 text-3xl font-bold text-[#14243A]">{counts.open}</p>
        </div>
        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5">
          <div className="flex items-center justify-between">
            <p className="text-sm text-[#596477]">In Progress</p>
            <Clock3 className="text-blue-600" size={20} />
          </div>
          <p className="mt-2 text-3xl font-bold text-[#14243A]">{counts.inProgress}</p>
        </div>
        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5">
          <div className="flex items-center justify-between">
            <p className="text-sm text-[#596477]">Resolved</p>
            <CheckCircle2 className="text-emerald-600" size={20} />
          </div>
          <p className="mt-2 text-3xl font-bold text-[#14243A]">{counts.resolved}</p>
        </div>
      </div>

      {showCreate && canWrite && (
        <form
          onSubmit={createEscalation}
          className="space-y-4 rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm"
        >
          <div>
            <h3 className="font-bold text-[#14243A]">Create New Escalation</h3>
            <p className="mt-1 text-sm text-[#596477]">
              Select an invoice and describe the issue requiring human attention.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <label className="space-y-1 text-sm font-medium text-[#14243A]">
              Invoice
              <select
                required
                value={invoiceId}
                onChange={(event) => setInvoiceId(event.target.value)}
                className={inputClass}
              >
                <option value="">Select an invoice</option>
                {invoices.map((invoice) => (
                  <option key={invoice.id} value={invoice.id}>
                    {invoiceLabel(invoice)}
                  </option>
                ))}
              </select>
            </label>

            <label className="space-y-1 text-sm font-medium text-[#14243A]">
              Priority
              <select
                value={priority}
                onChange={(event) =>
                  setPriority(event.target.value as EscalationPriority)
                }
                className={inputClass}
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </label>
          </div>

          <label className="block space-y-1 text-sm font-medium text-[#14243A]">
            Reason
            <textarea
              required
              minLength={5}
              maxLength={5000}
              rows={4}
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              placeholder="Describe why this invoice needs human attention..."
              className={inputClass}
            />
          </label>

          {canWrite && (
            <label className="block space-y-1 text-sm font-medium text-[#14243A]">
              Assign reviewer (optional)
              <select
                value={initialAssignee}
                onChange={(event) => setInitialAssignee(event.target.value)}
                className={inputClass}
              >
                <option value="">Unassigned</option>
                {users.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.email} ({item.role})
                  </option>
                ))}
              </select>
            </label>
          )}

          <div className="flex flex-wrap gap-2">
            <button type="submit" disabled={saving || !invoiceId || reason.trim().length < 5} className={buttonClass}>
              {saving ? "Creating..." : "Create Escalation"}
            </button>
            <button
              type="button"
              onClick={() => setShowCreate(false)}
              className="rounded-lg border border-[#DED6C5] px-4 py-2 text-sm font-semibold text-[#596477] hover:bg-[#F8F5EC]"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 items-start gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(360px,0.9fr)]">
        <section className="overflow-hidden rounded-xl border border-[#DED6C5] bg-[#FFFEFA] shadow-sm">
          <div className="border-b border-[#EDE7D8] p-5">
            <h3 className="font-bold text-[#14243A]">Escalation Records</h3>
            <p className="mt-1 text-sm text-[#596477]">
              {loading ? "Loading..." : `${escalations.length} records`}
            </p>
          </div>

          {loading ? (
            <p className="p-8 text-center text-sm text-[#596477]">Loading escalations...</p>
          ) : escalations.length === 0 ? (
            <div className="p-10 text-center">
              <ShieldAlert className="mx-auto text-[#C6A15B]" size={32} />
              <p className="mt-3 font-semibold text-[#14243A]">No escalations yet</p>
              <p className="mt-1 text-sm text-[#596477]">
                Create an escalation when an invoice needs human attention.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-[#EDE7D8]">
              {escalations.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => void loadDetails(item.id)}
                  className={`w-full p-5 text-left transition hover:bg-[#F8F5EC] ${
                    selected?.id === item.id ? "bg-[#F8F5EC]" : ""
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold text-[#14243A]">
                      Escalation #{item.id} · Invoice #{item.invoice_id}
                    </span>
                    <StatusBadge status={item.status} />
                  </div>
                  <p className="mt-2 line-clamp-2 text-sm text-[#596477]">
                    {item.reason}
                  </p>
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                    <PriorityBadge priority={item.priority} />
                    <span className="text-xs text-[#7B8798]">
                      {formatDate(item.created_at)}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="min-w-0 rounded-xl border border-[#DED6C5] bg-[#FFFEFA] shadow-sm">
          {!selected ? (
            <div className="p-10 text-center">
              <MessageSquare className="mx-auto text-[#C6A15B]" size={30} />
              <p className="mt-3 font-semibold text-[#14243A]">
                Select an escalation
              </p>
              <p className="mt-1 text-sm text-[#596477]">
                Its details, comments, and available actions will appear here.
              </p>
            </div>
          ) : detailLoading ? (
            <p className="p-8 text-center text-sm text-[#596477]">Loading details...</p>
          ) : (
            <div className="space-y-5 p-5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h3 className="font-bold text-[#14243A]">
                    Escalation #{selected.id}
                  </h3>
                  <p className="mt-1 text-sm text-[#596477]">
                    Invoice #{selected.invoice_id}
                  </p>
                </div>
                <StatusBadge status={selected.status} />
              </div>

              <div className="flex flex-wrap gap-2">
                <PriorityBadge priority={selected.priority} />
                <span className="rounded-full bg-[#EDE7D8] px-3 py-1 text-xs font-semibold text-[#596477]">
                  Created by user #{selected.created_by_user_id}
                </span>
                <span className="rounded-full bg-[#EDE7D8] px-3 py-1 text-xs font-semibold text-[#596477]">
                  {selected.assigned_to_user_id
                    ? `Assigned to user #${selected.assigned_to_user_id}`
                    : "Unassigned"}
                </span>
              </div>

              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-[#7B8798]">
                  Reason
                </p>
                <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-[#14243A]">
                  {selected.reason}
                </p>
              </div>

              <div className="grid grid-cols-1 gap-3 rounded-lg bg-[#F8F5EC] p-3 text-sm sm:grid-cols-2">
                <div>
                  <p className="text-xs text-[#7B8798]">Created</p>
                  <p className="mt-1 font-medium text-[#14243A]">{formatDate(selected.created_at)}</p>
                </div>
                <div>
                  <p className="text-xs text-[#7B8798]">Last Updated</p>
                  <p className="mt-1 font-medium text-[#14243A]">{formatDate(selected.updated_at)}</p>
                </div>
              </div>

              {selected.resolution_notes && (
                <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3">
                  <p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">
                    Resolution Notes
                  </p>
                  <p className="mt-2 whitespace-pre-wrap text-sm text-emerald-900">
                    {selected.resolution_notes}
                  </p>
                </div>
              )}

              {canWrite && selected.status !== "resolved" && (
                <div className="space-y-2 border-t border-[#EDE7D8] pt-4">
                  <label className="block text-sm font-semibold text-[#14243A]">
                    Assign reviewer
                  </label>
                  <div className="flex flex-wrap gap-2">
                    <select
                      value={assigneeId}
                      onChange={(event) => setAssigneeId(event.target.value)}
                      className={`${inputClass} min-w-0 flex-1`}
                    >
                      <option value="">Choose an active reviewer</option>
                      {users.map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.email} ({item.role})
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      onClick={() => void assignReviewer()}
                      disabled={saving || !assigneeId}
                      className={buttonClass}
                    >
                      Assign
                    </button>
                  </div>
                </div>
              )}

              {canWrite && (
                <div className="space-y-3 border-t border-[#EDE7D8] pt-4">
                  <h4 className="text-sm font-bold text-[#14243A]">Status Actions</h4>

                  {selected.status === "open" && (
                    <button
                      type="button"
                      onClick={() => void updateStatus("in_progress")}
                      disabled={saving}
                      className={buttonClass}
                    >
                      Start Working
                    </button>
                  )}

                  {selected.status !== "resolved" && (
                    <>
                      <label className="block space-y-1 text-sm font-medium text-[#14243A]">
                        Resolution notes (required to resolve)
                        <textarea
                          rows={3}
                          maxLength={5000}
                          value={resolutionNotes}
                          onChange={(event) => setResolutionNotes(event.target.value)}
                          placeholder="Describe the resolution..."
                          className={inputClass}
                        />
                      </label>
                      <button
                        type="button"
                        onClick={() => void updateStatus("resolved")}
                        disabled={saving || !resolutionNotes.trim()}
                        className="rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        Resolve Escalation
                      </button>
                    </>
                  )}

                  {selected.status === "resolved" && (
                    <button
                      type="button"
                      onClick={() => void updateStatus("open")}
                      disabled={saving}
                      className="rounded-lg border border-amber-300 px-4 py-2 text-sm font-semibold text-amber-800 hover:bg-amber-50 disabled:opacity-50"
                    >
                      Reopen Escalation
                    </button>
                  )}
                </div>
              )}

              <div className="border-t border-[#EDE7D8] pt-4">
                <div className="flex items-center gap-2">
                  <MessageSquare size={18} className="text-[#C6A15B]" />
                  <h4 className="font-bold text-[#14243A]">
                    Comments ({comments.length})
                  </h4>
                </div>

                {comments.length === 0 ? (
                  <p className="mt-3 text-sm text-[#7B8798]">
                    No comments have been added.
                  </p>
                ) : (
                  <div className="mt-3 space-y-3">
                    {comments.map((comment) => (
                      <div key={comment.id} className="rounded-lg bg-[#F8F5EC] p-3">
                        <div className="flex flex-wrap justify-between gap-2">
                          <span className="text-xs font-semibold text-[#14243A]">
                            User #{comment.author_user_id}
                          </span>
                          <span className="text-xs text-[#7B8798]">
                            {formatDate(comment.created_at)}
                          </span>
                        </div>
                        <p className="mt-2 whitespace-pre-wrap text-sm text-[#596477]">
                          {comment.comment}
                        </p>
                      </div>
                    ))}
                  </div>
                )}

                {canWrite && (
                  <form onSubmit={addComment} className="mt-4 space-y-2">
                    <textarea
                      required
                      minLength={1}
                      maxLength={5000}
                      rows={3}
                      value={commentText}
                      onChange={(event) => setCommentText(event.target.value)}
                      placeholder="Write a comment..."
                      className={inputClass}
                    />
                    <button
                      type="submit"
                      disabled={saving || !commentText.trim()}
                      className={buttonClass}
                    >
                      Add Comment
                    </button>
                  </form>
                )}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

