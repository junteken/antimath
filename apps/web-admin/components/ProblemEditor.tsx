"use client"

import { useState } from "react"
import { InlineMath } from "react-katex"
import { useDebounce } from "@/hooks/useDebounce"

interface ProblemEditorProps {
  initialValue: string
  onSave: (value: string) => void
  onCancel: () => void
}

/**
 * ProblemEditor Component
 *
 * 사이드 바이 사이드 레이아웃의 LaTeX 에디터와 실시간 미리보기 컴포넌트
 *
 * @param initialValue - 초기 LaTeX 값
 * @param onSave - 저장 버튼 클릭 시 호출되는 콜백
 * @param onCancel - 취소 버튼 클릭 시 호출되는 콜백
 */
export default function ProblemEditor({
  initialValue,
  onSave,
  onCancel,
}: ProblemEditorProps) {
  const [latex, setLatex] = useState(initialValue)
  const debouncedLatex = useDebounce(latex, 300)

  const handleSave = () => {
    onSave(latex)
  }

  return (
    <div className="flex flex-col gap-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <label className="text-xs font-bold text-primary uppercase">
          Editing LaTeX
        </label>
        <div className="flex gap-2">
          <button
            onClick={onCancel}
            className="px-3 py-1.5 rounded bg-white dark:bg-slate-700 border border-border-light dark:border-slate-600 text-xs font-bold shadow-sm hover:bg-slate-50 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            className="px-3 py-1.5 rounded bg-primary text-white text-xs font-bold shadow-sm hover:bg-primary-dark transition-colors"
          >
            Save
          </button>
        </div>
      </div>

      {/* Side-by-side Editor and Preview */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Left: Textarea */}
        <div className="flex flex-col gap-2">
          <label className="text-[10px] font-bold text-text-sub-light uppercase">
            LaTeX Source
          </label>
          <textarea
            value={latex}
            onChange={(e) => setLatex(e.target.value)}
            className="w-full h-48 p-3 rounded-lg bg-slate-50 dark:bg-slate-900 border-2 border-primary font-mono text-sm text-text-main-light dark:text-text-main-dark focus:ring-0 resize-none"
            placeholder="Enter LaTeX formula..."
          />
        </div>

        {/* Right: Preview */}
        <div className="flex flex-col gap-2">
          <label className="text-[10px] font-bold text-text-sub-light uppercase">
            Preview (300ms debounce)
          </label>
          <div
            data-testid="latex-preview"
            className="w-full h-48 p-3 rounded-lg border border-border-light dark:border-border-dark bg-slate-50 dark:bg-slate-800/50 flex items-center justify-center overflow-auto"
          >
            {debouncedLatex ? (
              <InlineMath math={debouncedLatex} />
            ) : (
              <span className="text-sm text-slate-400">
                Enter LaTeX to see preview
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
