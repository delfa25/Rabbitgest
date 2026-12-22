import { X } from "lucide-react";
import { useEffect, type ReactNode } from "react";

export function Modal({
  open,
  title,
  onClose,
  children,
  footer,
  wide = false,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
  footer?: ReactNode;
  wide?: boolean;
}) {
  useEffect(() => {
    if (!open) return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center bg-encre/50 p-4 backdrop-blur-sm"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
    >
      <div
        className={`flex max-h-[90vh] w-full flex-col overflow-hidden rounded-2xl border border-beige-fauve/60 border-t-4 border-t-fauve bg-white shadow-modal ${
          wide ? "max-w-3xl" : "max-w-xl"
        }`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-beige-soft bg-beige-cream/60 px-5 py-3.5">
          <h3 className="text-base font-bold text-fauve-dark">{title}</h3>
          <button
            type="button"
            className="rounded-lg p-1.5 text-encre-soft transition hover:bg-beige-soft/50 hover:text-fauve-dark"
            onClick={onClose}
            aria-label="Fermer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="overflow-y-auto p-5">{children}</div>
        {footer && (
          <div className="flex justify-end gap-2.5 border-t border-beige-soft bg-beige-cream/60 px-5 py-3">
            {footer}
          </div>
        )}
      </div>
    </div>
  );
}

export function ConfirmDeleteModal({
  open,
  title,
  message,
  loading = false,
  onCancel,
  onConfirm,
}: {
  open: boolean;
  title: string;
  message: string;
  loading?: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  return (
    <Modal
      open={open}
      title={title}
      onClose={onCancel}
      footer={
        <>
          <button type="button" className="ui-btn" onClick={onCancel} disabled={loading}>
            Annuler
          </button>
          <button type="button" className="ui-btn-danger" onClick={onConfirm} disabled={loading}>
            {loading ? "Suppression…" : "Confirmer la suppression"}
          </button>
        </>
      }
    >
      <p className="text-sm text-encre">{message}</p>
    </Modal>
  );
}
