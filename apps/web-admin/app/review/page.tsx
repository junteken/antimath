"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { InlineMath } from "react-katex";

type ProblemStatus = "verified" | "needs_review" | "pending";

type Problem = {
  id: string;
  file_id: string;
  file_name: string;
  problem_number: string;
  question: string;
  options?: string[];
  answer?: string | null;
  status: ProblemStatus;
  uploaded_at: string;
  subject?: string;
  difficulty?: string;
  tags?: string;
  page_number?: number;
  page_image_index?: number;
  bbox?: number[] | null;
  cropped_image?: string | null;
};

type UploadedFile = {
  id: string;
  name: string;
  size: number;
  type: string;
  uploadedAt: string;
  status: "success" | "error" | "uploading";
  problemsCount: number;
  error?: string;
};

const FILES_STORAGE_KEY = "antimath_uploaded_files";
const PROBLEMS_STORAGE_KEY = "antimath_problems";
const REVIEW_PROBLEMS_KEY = "antimath_review_problems";

export default function ReviewPage() {
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [selectedFile, setSelectedFile] = useState<UploadedFile | null>(null);
  const [problems, setProblems] = useState<Problem[]>([]);
  const [pageImages, setPageImages] = useState<string[]>([]);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editedLatex, setEditedLatex] = useState("");

  // Load files and problems from localStorage on mount
  useEffect(() => {
    if (typeof window !== "undefined") {
      console.log("=== Review page: Loading data from localStorage ===");

      try {
        // Load uploaded files
        const filesStored = localStorage.getItem(FILES_STORAGE_KEY);
        console.log("=== Files in localStorage ===", filesStored ? "Found" : "Not found");
        let loadedFiles: UploadedFile[] = [];

        if (filesStored) {
          const parsedFiles: UploadedFile[] = JSON.parse(filesStored);
          console.log("=== Parsed files ===", parsedFiles.length);
          loadedFiles = parsedFiles.filter(f => f.status === "success" && f.problemsCount > 0);
          console.log("=== Filtered success files ===", loadedFiles.length);
          setFiles(loadedFiles);

          // Select first file by default
          const firstSuccessFile = loadedFiles[0];
          if (firstSuccessFile) {
            console.log("=== Selected first file ===", firstSuccessFile.name);
            setSelectedFile(firstSuccessFile);
          }
        }

        // Load all problems (even if no files)
        const problemsStored = localStorage.getItem(PROBLEMS_STORAGE_KEY);
        console.log("=== Problems in localStorage ===", problemsStored ? "Found" : "Not found");

        if (problemsStored) {
          const allProblems: Problem[] = JSON.parse(problemsStored);
          console.log("=== Total problems in localStorage ===", allProblems.length);

          // If no files loaded, create file entries from problems
          if (loadedFiles.length === 0 && allProblems.length > 0) {
            console.log("=== No files found, creating from problems ===");

            // Group problems by file_id
            const problemsByFile: Record<string, Problem[]> = {};
            allProblems.forEach(p => {
              if (!problemsByFile[p.file_id]) {
                problemsByFile[p.file_id] = [];
              }
              problemsByFile[p.file_id].push(p);
            });

            console.log("=== Problems grouped by file_id ===", Object.keys(problemsByFile));

            // Create file entries from grouped problems
            const fileEntries: UploadedFile[] = Object.entries(problemsByFile).map(([fileId, probs]) => ({
              id: fileId,
              name: probs[0]?.file_name || `File ${fileId}`,
              size: 0,
              type: "application/pdf",
              uploadedAt: probs[0]?.uploaded_at || new Date().toISOString(),
              status: "success" as const,
              problemsCount: probs.length,
            }));

            console.log("=== Created file entries ===", fileEntries.length);
            setFiles(fileEntries);
            if (fileEntries.length > 0) {
              console.log("=== Selected first file from created entries ===", fileEntries[0].name);
              setSelectedFile(fileEntries[0]);
            }
          } else {
            console.log("=== Files loaded, skipping file creation ===");
          }
        }
      } catch (error) {
        console.error("=== Failed to load data ===", error);
      }
    }
  }, []);

  // Load problems and page images when selected file changes
  useEffect(() => {
    if (selectedFile && typeof window !== "undefined") {
      try {
        const problemsStored = localStorage.getItem(PROBLEMS_STORAGE_KEY);
        if (problemsStored) {
          const allProblems: Problem[] = JSON.parse(problemsStored);

          // Filter problems for selected file
          const fileProblems = allProblems.filter(p => p.file_id === selectedFile.id);

          // Merge with review metadata if exists
          const reviewStored = localStorage.getItem(REVIEW_PROBLEMS_KEY);
          if (reviewStored) {
            const reviewData: Record<string, Partial<Problem>> = JSON.parse(reviewStored);
            const mergedProblems = fileProblems.map(p => ({
              ...p,
              ...reviewData[p.id],
              status: reviewData[p.id]?.status || p.status as ProblemStatus
            }));
            setProblems(mergedProblems);
          } else {
            setProblems(fileProblems);
          }
        }

        // Load page images
        const pageImagesKey = `antimath_page_images_${selectedFile.id}`;
        const pageImagesStored = localStorage.getItem(pageImagesKey);
        if (pageImagesStored) {
          const images: string[] = JSON.parse(pageImagesStored);
          setPageImages(images);
        } else {
          setPageImages([]);
        }
      } catch (error) {
        console.error("Failed to load problems:", error);
      }
    }
  }, [selectedFile]);

  const handleStatusChange = (problemId: string, newStatus: ProblemStatus) => {
    const updatedProblems = problems.map((p) =>
      p.id === problemId ? { ...p, status: newStatus } : p
    );
    setProblems(updatedProblems);
    saveReviewMetadata(updatedProblems);
  };

  const handleEditLatex = (problem: Problem) => {
    setEditingId(problem.id);
    setEditedLatex(problem.question);
  };

  const handleSaveLatex = (problemId: string) => {
    const updatedProblems = problems.map((p) =>
      p.id === problemId ? { ...p, question: editedLatex, status: "verified" as ProblemStatus } : p
    );
    setProblems(updatedProblems);
    saveReviewMetadata(updatedProblems);
    saveToProblemsStorage(problemId, editedLatex);
    setEditingId(null);
  };

  const handleCancelEdit = () => {
    setEditingId(null);
    setEditedLatex("");
  };

  const handleMetadataChange = (problemId: string, field: keyof Problem, value: string) => {
    const updatedProblems = problems.map((p) =>
      p.id === problemId ? { ...p, [field]: value } : p
    );
    setProblems(updatedProblems);
    saveReviewMetadata(updatedProblems);
  };

  const saveReviewMetadata = (problemsToSave: Problem[]) => {
    try {
      const metadata: Record<string, Partial<Problem>> = {};
      problemsToSave.forEach(p => {
        metadata[p.id] = {
          id: p.id,
          status: p.status,
          subject: p.subject,
          difficulty: p.difficulty,
          tags: p.tags,
        };
      });
      localStorage.setItem(REVIEW_PROBLEMS_KEY, JSON.stringify(metadata));
    } catch (error) {
      console.error("Failed to save review metadata:", error);
    }
  };

  const saveToProblemsStorage = (problemId: string, newQuestion: string) => {
    try {
      const problemsStored = localStorage.getItem(PROBLEMS_STORAGE_KEY);
      if (problemsStored) {
        const allProblems: Problem[] = JSON.parse(problemsStored);
        const updatedAll = allProblems.map(p =>
          p.id === problemId ? { ...p, question: newQuestion } : p
        );
        localStorage.setItem(PROBLEMS_STORAGE_KEY, JSON.stringify(updatedAll));
      }
    } catch (error) {
      console.error("Failed to save to problems storage:", error);
    }
  };

  const stats = {
    total: problems.length,
    verified: problems.filter((p) => p.status === "verified").length,
  };

  const getStatusBadge = (status: ProblemStatus) => {
    switch (status) {
      case "verified":
        return (
          <span className="px-2.5 py-0.5 rounded-full bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 text-xs font-bold uppercase tracking-wide border border-green-200 dark:border-green-800">
            Verified
          </span>
        );
      case "needs_review":
        return (
          <span className="px-2.5 py-0.5 rounded-full bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-400 text-xs font-bold uppercase tracking-wide border border-amber-200 dark:border-amber-800">
            Needs Review
          </span>
        );
      case "pending":
        return (
          <span className="px-2.5 py-0.5 rounded-full bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300 text-xs font-bold uppercase tracking-wide border border-slate-300 dark:border-slate-600">
            Pending
          </span>
        );
    }
  };

  const getCroppedImage = (problem: Problem) => {
    // First, check if backend provided a pre-cropped image
    if (problem.cropped_image) {
      return problem.cropped_image;
    }

    // Fallback: show full page image if cropped_image not available
    if (problem.page_image_index === undefined || !pageImages[problem.page_image_index]) {
      return null;
    }

    const pageImage = pageImages[problem.page_image_index];

    // If bbox exists, we could crop the image client-side
    // For now, return the full page image as fallback
    // TODO: Implement client-side cropping using bbox if needed
    return pageImage;
  };

  return (
    <div className="min-h-screen flex flex-col bg-background-light dark:bg-background-dark overflow-x-hidden text-text-main-light dark:text-text-main-dark">
      {/* Header */}
      <header className="sticky top-0 z-50 bg-surface-light dark:bg-surface-dark border-b border-border-light dark:border-border-dark px-6 py-3 shadow-sm">
        <div className="max-w-[1400px] mx-auto flex items-center justify-between">
          <Link href="/" className="flex items-center gap-4 text-text-main-light dark:text-white">
            <div className="size-8 bg-primary/10 rounded-lg flex items-center justify-center text-primary">
              <span className="material-symbols-outlined">calculate</span>
            </div>
            <h2 className="text-xl font-bold leading-tight tracking-[-0.015em]">MathExtract Pro</h2>
          </Link>
          <div className="flex gap-3">
            <button
              onClick={() => {
                if (typeof window !== "undefined") {
                  if (confirm("Are you sure you want to clear all data? This will remove all uploaded files and problems.")) {
                    // Clear all antimath-related localStorage
                    Object.keys(localStorage)
                      .filter(key => key.startsWith("antimath_"))
                      .forEach(key => localStorage.removeItem(key));
                    // Reset state
                    setFiles([]);
                    setSelectedFile(null);
                    setProblems([]);
                    setPageImages([]);
                    alert("All data cleared. Please upload your PDF again.");
                    window.location.href = "/upload";
                  }
                }
              }}
              className="flex items-center justify-center rounded-lg h-10 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 hover:bg-red-100 dark:hover:bg-red-900/30 transition-colors px-4 text-sm font-bold gap-2 text-red-600 dark:text-red-400"
            >
              <span className="material-symbols-outlined text-[20px]">delete</span>
              <span>Clear All</span>
            </button>
            <Link
              href="/upload"
              className="flex items-center justify-center rounded-lg h-10 bg-background-light dark:bg-background-dark border border-border-light dark:border-border-dark hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors px-4 text-sm font-bold gap-2"
            >
              <span className="material-symbols-outlined text-[20px]">upload_file</span>
              <span>Upload</span>
            </Link>
            <button className="flex items-center justify-center rounded-lg h-10 px-6 bg-primary hover:bg-primary-dark text-white shadow-md shadow-primary/20 transition-all text-sm font-bold gap-2">
              <span className="material-symbols-outlined text-[20px]">save_alt</span>
              <span>Save & Export</span>
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 w-full max-w-[1400px] mx-auto px-4 sm:px-6 lg:px-8 py-8 flex flex-col gap-8">
        {/* Breadcrumbs & Title */}
        <div className="flex flex-col gap-6">
          <nav className="flex flex-wrap items-center gap-2 text-sm text-text-sub-light dark:text-text-sub-dark">
            <Link href="/" className="hover:text-primary transition-colors">
              Home
            </Link>
            <span className="material-symbols-outlined text-[16px]">chevron_right</span>
            <span className="text-text-main-light dark:text-text-main-dark font-medium">
              Review Problems
            </span>
          </nav>

          <div className="flex flex-col md:flex-row md:items-end justify-between gap-6">
            <div className="flex flex-col gap-2">
              <h1 className="text-text-main-light dark:text-white text-3xl font-bold tracking-tight">
                Review Problems
              </h1>
              <p className="text-text-sub-light dark:text-text-sub-dark">
                Verify extracted formulas and update meta-data.
              </p>
            </div>

            {/* Progress Stats */}
            <div className="w-full md:w-80 bg-surface-light dark:bg-surface-dark p-4 rounded-xl border border-border-light dark:border-border-dark shadow-sm">
              <div className="flex justify-between items-center mb-2">
                <span className="text-xs font-bold text-text-sub-light dark:text-text-sub-dark uppercase tracking-wider">
                  Extraction Progress
                </span>
                <span className="text-sm font-bold text-primary">
                  {stats.verified}/{stats.total} Verified
                </span>
              </div>
              <div className="h-2 w-full bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                <div
                  className="h-full bg-primary rounded-full transition-all duration-500"
                  style={{ width: `${stats.total > 0 ? (stats.verified / stats.total) * 100 : 0}%` }}
                ></div>
              </div>
            </div>
          </div>
        </div>

        {/* File Selection */}
        {files.length > 0 && (
          <div className="bg-surface-light dark:bg-surface-dark rounded-xl border border-border-light dark:border-border-dark p-4 shadow-sm">
            <div className="flex items-center gap-4 mb-3">
              <span className="material-symbols-outlined text-primary">description</span>
              <h3 className="text-sm font-bold text-text-main-light dark:text-text-main-dark">
                Select PDF File
              </h3>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {files.map((file) => (
                <button
                  key={file.id}
                  onClick={() => setSelectedFile(file)}
                  className={`p-4 rounded-lg border text-left transition-all ${
                    selectedFile?.id === file.id
                      ? "border-primary bg-primary/5 ring-2 ring-primary/20"
                      : "border-border-light dark:border-border-dark hover:border-primary/50 hover:bg-slate-50 dark:hover:bg-slate-800"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div className="size-10 rounded-lg bg-red-100 text-red-600 dark:bg-red-900/30 dark:text-red-400 flex items-center justify-center flex-shrink-0">
                      <span className="material-symbols-outlined">picture_as_pdf</span>
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-semibold truncate text-text-main-light dark:text-text-main-dark">
                        {file.name}
                      </p>
                      <p className="text-xs text-text-sub-light dark:text-text-sub-dark">
                        {file.problemsCount} problems
                      </p>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Selected File Info */}
        {selectedFile && (
          <div className="bg-primary/5 dark:bg-primary/10 rounded-xl border border-primary/20 p-4">
            <div className="flex items-center gap-3">
              <div className="size-10 rounded-lg bg-primary/20 text-primary flex items-center justify-center">
                <span className="material-symbols-outlined">folder_open</span>
              </div>
              <div className="flex-1">
                <p className="text-sm font-bold text-primary">Currently Reviewing</p>
                <p className="text-lg font-semibold text-text-main-light dark:text-text-main-dark">
                  {selectedFile.name}
                </p>
              </div>
              <div className="text-right">
                <p className="text-xs text-text-sub-light dark:text-text-sub-dark">Total Problems</p>
                <p className="text-2xl font-bold text-primary">{problems.length}</p>
              </div>
            </div>
          </div>
        )}

        {/* Problem List - Compact View with Images */}
        <div className="flex flex-col gap-4">
          {problems.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-20 text-center bg-surface-light dark:bg-surface-dark rounded-xl border border-border-light dark:border-border-dark">
              <span className="material-symbols-outlined text-6xl text-text-sub-light dark:text-text-sub-dark mb-4">
                search_off
              </span>
              <h3 className="text-lg font-semibold text-text-main-light dark:text-text-main-dark mb-2">
                No problems found
              </h3>
              <p className="text-text-sub-light dark:text-text-sub-dark">
                Upload a PDF to extract math problems
              </p>
            </div>
          ) : (
            problems.map((problem, index) => {
              const croppedImage = getCroppedImage(problem);

              return (
                <div
                  key={problem.id}
                  className={`group bg-surface-light dark:bg-surface-dark rounded-xl border ${
                    editingId === problem.id
                      ? "border-2 border-primary shadow-lg"
                      : "border-border-light dark:border-border-dark shadow-sm hover:border-primary/30"
                  } transition-all overflow-hidden`}
                >
                  {/* Main Content */}
                  <div className="flex flex-col lg:flex-row">
                    {/* Left: Original Source Image */}
                    <div className="lg:w-1/3 p-4 border-b lg:border-b-0 lg:border-r border-border-light dark:border-border-dark">
                      <label className="text-xs font-bold text-text-sub-light dark:text-text-sub-dark uppercase mb-2 block">
                        Original Source
                      </label>
                      {croppedImage ? (
                        <div className="relative w-full aspect-[3/2] bg-slate-100 dark:bg-slate-900 rounded-lg overflow-hidden border border-border-light dark:border-border-dark">
                          <img
                            src={`data:image/png;base64,${croppedImage}`}
                            alt={`Problem ${problem.problem_number}`}
                            className="w-full h-full object-contain"
                          />
                        </div>
                      ) : (
                        <div className="relative w-full aspect-[3/2] bg-slate-100 dark:bg-slate-900 rounded-lg flex items-center justify-center border border-border-light dark:border-border-dark">
                          <span className="text-sm text-slate-400">No image available</span>
                        </div>
                      )}
                    </div>

                    {/* Right: Problem Content and Actions */}
                    <div className="flex-1 p-4">
                      {/* Problem Header */}
                      <div className="flex items-center gap-4 mb-3">
                        <div className="flex items-center justify-center size-10 rounded-full bg-primary/10 text-primary font-bold flex-shrink-0">
                          {String(index + 1).padStart(2, "0")}
                        </div>
                        <div className="flex-shrink-0">
                          {getStatusBadge(problem.status)}
                        </div>
                        <div className="flex-1 text-sm text-text-sub-light dark:text-text-sub-dark">
                          Page {problem.page_number || 1}
                        </div>
                        <div className="flex items-center gap-2 flex-shrink-0">
                          {editingId === problem.id ? (
                            <>
                              <button
                                onClick={handleCancelEdit}
                                className="px-3 py-1.5 rounded bg-white dark:bg-slate-700 border border-border-light dark:border-slate-600 text-xs font-bold shadow-sm hover:bg-slate-50 transition-colors"
                              >
                                Cancel
                              </button>
                              <button
                                onClick={() => handleSaveLatex(problem.id)}
                                className="px-3 py-1.5 rounded bg-primary text-white text-xs font-bold shadow-sm hover:bg-primary-dark transition-colors"
                              >
                                Save
                              </button>
                            </>
                          ) : (
                            <>
                              <button
                                onClick={() => handleEditLatex(problem)}
                                className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700 text-text-sub-light dark:text-text-sub-dark transition-colors"
                                title="Edit LaTeX"
                              >
                                <span className="material-symbols-outlined text-[20px]">edit</span>
                              </button>
                              <select
                                value={problem.status}
                                onChange={(e) => handleStatusChange(problem.id, e.target.value as ProblemStatus)}
                                className="h-8 px-2 rounded border-border-light dark:border-slate-600 bg-white dark:bg-slate-700 text-xs focus:border-primary focus:ring-primary"
                              >
                                <option value="pending">Pending</option>
                                <option value="needs_review">Review</option>
                                <option value="verified">Verified</option>
                              </select>
                            </>
                          )}
                        </div>
                      </div>

                      {/* Problem Content */}
                      {editingId === problem.id ? (
                        <div className="flex flex-col gap-3 mb-3">
                          <label className="text-xs font-bold text-primary uppercase">Editing LaTeX</label>
                          <textarea
                            value={editedLatex}
                            onChange={(e) => setEditedLatex(e.target.value)}
                            className="w-full h-24 p-3 rounded-lg bg-slate-50 dark:bg-slate-900 border-2 border-primary font-mono text-sm text-text-main-light dark:text-text-main-dark focus:ring-0 resize-none"
                          />
                          <div className="p-3 rounded-lg border border-border-light dark:border-border-dark bg-slate-50 dark:bg-slate-800/50 min-h-[60px] flex items-center">
                            <InlineMath math={editedLatex} />
                          </div>
                        </div>
                      ) : (
                        <div className="p-4 rounded-lg bg-slate-50 dark:bg-slate-900 border border-border-light dark:border-border-dark mb-3">
                          <InlineMath math={problem.question} />
                        </div>
                      )}

                      {/* Metadata Footer */}
                      <div className="flex flex-wrap gap-4">
                        <div className="flex items-center gap-2">
                          <label className="text-[10px] font-bold text-text-sub-light uppercase">Subject</label>
                          <select
                            value={problem.subject || "Calculus"}
                            onChange={(e) => handleMetadataChange(problem.id, "subject", e.target.value)}
                            className="h-8 px-2 rounded border-border-light dark:border-slate-600 bg-white dark:bg-slate-700 text-xs text-text-main-light dark:text-text-main-dark focus:border-primary focus:ring-primary"
                          >
                            <option>Calculus</option>
                            <option>Algebra</option>
                            <option>Geometry</option>
                            <option>Statistics</option>
                            <option>Trigonometry</option>
                          </select>
                        </div>
                        <div className="flex items-center gap-2">
                          <label className="text-[10px] font-bold text-text-sub-light uppercase">Difficulty</label>
                          <select
                            value={problem.difficulty || ""}
                            onChange={(e) => handleMetadataChange(problem.id, "difficulty", e.target.value)}
                            className="h-8 px-2 rounded border-border-light dark:border-slate-600 bg-white dark:bg-slate-700 text-xs text-text-main-light dark:text-text-main-dark focus:border-primary focus:ring-primary"
                          >
                            <option value="">Select...</option>
                            <option>Easy</option>
                            <option>Medium</option>
                            <option>Hard</option>
                          </select>
                        </div>
                        <div className="flex items-center gap-2 flex-1">
                          <label className="text-[10px] font-bold text-text-sub-light uppercase">Tags</label>
                          <input
                            type="text"
                            value={problem.tags || ""}
                            onChange={(e) => handleMetadataChange(problem.id, "tags", e.target.value)}
                            placeholder="Add tags..."
                            className="flex-1 h-8 px-2 rounded border-border-light dark:border-slate-600 bg-white dark:bg-slate-700 text-xs text-text-main-light dark:text-text-main-dark focus:border-primary focus:ring-primary placeholder:text-slate-400"
                          />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </main>
    </div>
  );
}
