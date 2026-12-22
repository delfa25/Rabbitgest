import { Eye, Pencil, Trash2 } from "lucide-react";

export function RowActions({
  onPreview,
  onEdit,
  onDelete,
  canEdit = true,
  canDelete = true,
}: {
  onPreview: () => void;
  onEdit?: () => void;
  onDelete?: () => void;
  canEdit?: boolean;
  canDelete?: boolean;
}) {
  return (
    <div className="inline-flex items-center gap-1.5 whitespace-nowrap">
      <button
        type="button"
        onClick={onPreview}
        title="Aperçu"
        className="inline-flex items-center gap-1 rounded-lg border border-beige-soft bg-white px-2.5 py-1.5 text-xs font-semibold text-encre transition hover:border-fauve hover:bg-beige-cream hover:text-fauve-dark"
      >
        <Eye className="h-3.5 w-3.5" />
        <span>Aperçu</span>
      </button>
      {canEdit && onEdit && (
        <button
          type="button"
          onClick={onEdit}
          title="Modifier"
          className="inline-flex items-center gap-1 rounded-lg border border-beige-soft bg-white px-2.5 py-1.5 text-xs font-semibold text-encre transition hover:border-fauve hover:bg-beige-cream hover:text-fauve-dark"
        >
          <Pencil className="h-3.5 w-3.5" />
          <span>Modifier</span>
        </button>
      )}
      {canDelete && onDelete && (
        <button
          type="button"
          onClick={onDelete}
          title="Supprimer"
          className="inline-flex items-center gap-1 rounded-lg border border-red-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-red-700 transition hover:border-red-500 hover:bg-red-50"
        >
          <Trash2 className="h-3.5 w-3.5" />
          <span>Supprimer</span>
        </button>
      )}
    </div>
  );
}
