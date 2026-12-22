import { Download, FileSpreadsheet, Upload } from "lucide-react";
import { useState, type ChangeEvent, type FormEvent } from "react";
import { ApiError, apiFetch, apiFetchBlob } from "../api/client";
import type { ImportReport } from "../types/phase6";
import { Modal } from "./Modal";

export function ImportExcelModal({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [downloadingTpl, setDownloadingTpl] = useState(false);
  const [report, setReport] = useState<ImportReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleDownloadTemplate() {
    setError(null);
    setDownloadingTpl(true);
    try {
      const blob = await apiFetchBlob("/api/import/template");
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "modele_import_cuniculture.xlsx";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Téléchargement du modèle impossible");
    } finally {
      setDownloadingTpl(false);
    }
  }

  function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    setFile(e.target.files?.[0] ?? null);
    setError(null);
    setReport(null);
  }

  async function handleImport(e: FormEvent) {
    e.preventDefault();
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await apiFetch<ImportReport>("/api/import/excel", {
        method: "POST",
        body: formData,
      });
      setReport(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Import impossible");
    } finally {
      setUploading(false);
    }
  }

  return (
    <Modal open={open} title="Import Excel administrateur (.xlsx)" onClose={onClose} wide>
      <div className="space-y-4">
        {error && (
          <div className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">
            {error}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-beige-soft bg-fond p-4">
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-xl bg-fauve/10 text-fauve-dark">
              <FileSpreadsheet className="h-5 w-5" />
            </div>
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-encre-soft">
                Étape 1 — Modèle vierge
              </div>
              <div className="text-sm font-bold text-encre">
                Télécharger le format officiel à remplir
              </div>
            </div>
          </div>
          <button
            type="button"
            className="ui-btn"
            disabled={downloadingTpl}
            onClick={handleDownloadTemplate}
          >
            <Download className="h-4 w-4" />
            {downloadingTpl ? "Téléchargement…" : "Télécharger le modèle (.xlsx)"}
          </button>
        </div>

        <form onSubmit={handleImport} className="space-y-4">
          <label className="ui-field">
            Étape 2 — Sélectionner un fichier .xlsx (modèle rempli ou Suivie_lapin.xlsx)
            <input
              type="file"
              accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
              onChange={handleFileChange}
              className="rounded-xl border border-dashed border-beige-fauve bg-beige-cream/40 p-3 text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-fauve file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white hover:file:bg-fauve-light"
            />
          </label>
          <div className="flex justify-end gap-2">
            <button type="button" className="ui-btn" onClick={onClose}>
              Fermer
            </button>
            <button type="submit" className="ui-btn-primary" disabled={!file || uploading}>
              <Upload className="h-4 w-4" />
              {uploading ? "Import en cours…" : "Importer les données"}
            </button>
          </div>
        </form>

        {report && (
          <div className="ui-card space-y-3 bg-fond">
            <h4 className="text-sm font-bold text-fauve-dark">Rapport d'import</h4>
            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              <div className="ui-detail-box bg-white">
                <span>Lapins créés</span>
                <strong>{report.lapins_crees}</strong>
              </div>
              <div className="ui-detail-box bg-white">
                <span>Lapereaux générés</span>
                <strong>{report.lapereaux_crees}</strong>
              </div>
              <div className="ui-detail-box bg-white">
                <span>Saillies créées</span>
                <strong>{report.saillies_crees}</strong>
              </div>
              <div className="ui-detail-box bg-white">
                <span>Palpations créées</span>
                <strong>{report.palpations_crees}</strong>
              </div>
              <div className="ui-detail-box bg-white">
                <span>Mises bas créées</span>
                <strong>{report.mises_bas_crees}</strong>
              </div>
              <div className="ui-detail-box bg-white">
                <span>Dépenses créées</span>
                <strong>{report.depenses_crees}</strong>
              </div>
              <div className="ui-detail-box bg-white">
                <span>Lignes ignorées</span>
                <strong>{report.lignes_ignorees}</strong>
              </div>
            </div>

            {report.avertissements.length > 0 && (
              <div>
                <h4 className="mb-1.5 text-xs font-bold uppercase tracking-wider text-amber-800">
                  Avertissements ({report.avertissements.length})
                </h4>
                <ul className="max-h-44 space-y-1 overflow-y-auto rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                  {report.avertissements.map((w, idx) => (
                    <li key={`${w.feuille}-${w.ligne}-${idx}`}>
                      <strong>
                        {w.feuille} (ligne {w.ligne}) :
                      </strong>{" "}
                      {w.message}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
    </Modal>
  );
}
