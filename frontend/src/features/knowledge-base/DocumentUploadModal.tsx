import React, { useState } from "react";
import { UploadCloud, CheckCircle2, Loader2, FileText, AlertCircle } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { uploadDocument, uploadDocumentFile } from "@/lib/api";
import { UploadMode } from "@/lib/types";

interface DocumentUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function DocumentUploadModal({
  isOpen,
  onClose,
}: DocumentUploadModalProps) {
  const [mode, setMode] = useState<UploadMode>(UploadMode.FILE);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [result, setResult] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleClose = () => {
    setResult(null);
    setError(null);
    onClose();
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setResult(null);

    if (mode === UploadMode.FILE) {
      if (!selectedFile) {
        setError("Please select a .txt, .md, or .pdf file.");
        return;
      }
      setIsUploading(true);
      try {
        const res = await uploadDocumentFile(selectedFile, title);
        setResult(res);
      } catch (err: any) {
        setError(err.message || "Failed to upload document");
      } finally {
        setIsUploading(false);
      }
      return;
    }

    if (!title.trim() || content.trim().length < 10) {
      setError("Please provide a title and policy text (minimum 10 characters).");
      return;
    }

    setIsUploading(true);
    try {
      const res = await uploadDocument(title, content);
      setResult(res);
    } catch (err: any) {
      setError(err.message || "Failed to ingest document");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={(open) => !open && handleClose()}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-base">
            <UploadCloud className="w-5 h-5 text-primary" />
            Ingest Knowledge Base Document
          </DialogTitle>
          <DialogDescription className="text-xs">
            Upload a policy file (.txt, .md, .pdf up to 5 MB) or paste text. This replaces the knowledge base: existing embeddings are removed and only this document is embedded.
          </DialogDescription>
        </DialogHeader>

        {result ? (
          <div className="space-y-4 py-2">
            <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-900 dark:text-emerald-300 text-xs space-y-2">
              <div className="flex items-center gap-2 font-semibold text-sm">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                Ingestion Complete!
              </div>
              <p className="text-[11px] leading-relaxed">{result.message}</p>
              <div className="grid grid-cols-2 gap-2 pt-2 border-t border-emerald-500/20 font-mono text-[11px]">
                <div>Active Version: <strong>{result.active_version}</strong></div>
                <div>Chunks Created: <strong>{result.chunks_created}</strong></div>
                <div>Previous Embeddings: <strong>cleared</strong></div>
                <div>New Embeddings: <strong>{result.new_embeddings}</strong></div>
              </div>
            </div>
            <div className="flex justify-end">
              <Button size="sm" onClick={handleClose} className="text-xs">
                Close
              </Button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleUpload} className="space-y-3 pt-2">
            <div className="grid grid-cols-4 gap-1.5 p-1 rounded-lg bg-muted">
              <button
                type="button"
                onClick={() => {
                  setMode(UploadMode.FILE);
                  setError(null);
                }}
                className={`flex items-center justify-center gap-1.5 rounded-md py-1.5 text-xs font-medium transition-colors ${
                  mode === UploadMode.FILE
                    ? "bg-background text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                <UploadCloud className="w-3.5 h-3.5" />
                Upload File
              </button>
            </div>

            {error && (
              <div className="p-2.5 rounded bg-destructive/10 text-destructive text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <div className="space-y-1">
              <label className="text-xs font-medium text-foreground">
                Document Title {mode === UploadMode.FILE ? "(optional — defaults to filename)" : ""}
              </label>
              <Input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Return Policy 2026"
                className="text-xs h-8"
                required={mode === UploadMode.TEXT}
              />
            </div>

            {mode === UploadMode.FILE ? (
              <div className="space-y-1">
                <label className="text-xs font-medium text-foreground">
                  Policy File (.txt, .md, .pdf)
                </label>
                <input
                  type="file"
                  accept=".txt,.md,.pdf"
                  onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                  className="block w-full text-xs text-muted-foreground file:mr-3 file:py-1.5 file:px-3 file:rounded-md file:border file:border-input file:text-xs file:font-medium file:bg-background file:text-foreground hover:file:bg-muted cursor-pointer"
                />
              </div>
            ) : (
              <div className="space-y-1">
                <label className="text-xs font-medium text-foreground">Policy Text Content</label>
                <textarea
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  rows={5}
                  placeholder="Paste policy text here..."
                  className="w-full rounded-md border border-input bg-background p-2.5 text-xs text-foreground shadow-sm focus:outline-none focus:ring-1 focus:ring-ring"
                  required
                />
              </div>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" size="sm" onClick={handleClose} className="text-xs">
                Cancel
              </Button>
              <Button type="submit" size="sm" disabled={isUploading} className="text-xs">
                {isUploading ? (
                  <>
                    <Loader2 className="w-3.5 h-3.5 animate-spin mr-1.5" /> Re-indexing...
                  </>
                ) : (
                  <>
                    <UploadCloud className="w-3.5 h-3.5 mr-1.5" /> Ingest Document
                  </>
                )}
              </Button>
            </div>
          </form>
        )}
      </DialogContent>
    </Dialog>
  );
}
