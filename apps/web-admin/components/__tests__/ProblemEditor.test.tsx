import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react'
import ProblemEditor from '../ProblemEditor'

describe('ProblemEditor Component', () => {
  const mockOnSave = vi.fn()
  const mockOnCancel = vi.fn()

  beforeEach(() => {
    vi.useFakeTimers()
    vi.clearAllMocks()
  })

  it('should render textarea and preview side by side', () => {
    const latex = 'x = \\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}'
    render(
      <ProblemEditor
        initialValue={latex}
        onSave={mockOnSave}
        onCancel={mockOnCancel}
      />
    )

    // Check textarea exists
    const textarea = screen.getByRole('textbox')
    expect(textarea).toBeInTheDocument()
    expect(textarea).toHaveValue(latex)

    // Check preview exists
    expect(screen.getByTestId('latex-preview')).toBeInTheDocument()
  })

  it('should update preview in real-time with debounce', () => {
    render(
      <ProblemEditor
        initialValue=""
        onSave={mockOnSave}
        onCancel={mockOnCancel}
      />
    )

    const textarea = screen.getByRole('textbox')

    // Type LaTeX
    fireEvent.change(textarea, { target: { value: 'E = mc^2' } })

    // Preview should not update immediately
    expect(screen.getByText('Enter LaTeX to see preview')).toBeInTheDocument()

    // Fast-forward past debounce delay
    act(() => {
      vi.advanceTimersByTime(300)
    })

    // Now preview should update
    expect(screen.getByTestId('latex-preview')).toHaveTextContent('E = mc^2')
  })

  it('should handle empty LaTeX gracefully', () => {
    render(
      <ProblemEditor
        initialValue=""
        onSave={mockOnSave}
        onCancel={mockOnCancel}
      />
    )

    const preview = screen.getByTestId('latex-preview')
    expect(preview).toBeInTheDocument()
    expect(screen.getByText('Enter LaTeX to see preview')).toBeInTheDocument()
  })

  it('should call onSave when Save button clicked', () => {
    render(
      <ProblemEditor
        initialValue="test"
        onSave={mockOnSave}
        onCancel={mockOnCancel}
      />
    )

    const saveButton = screen.getByRole('button', { name: /save/i })
    fireEvent.click(saveButton)

    expect(mockOnSave).toHaveBeenCalledTimes(1)
  })

  it('should call onCancel when Cancel button clicked', () => {
    render(
      <ProblemEditor
        initialValue="test"
        onSave={mockOnSave}
        onCancel={mockOnCancel}
      />
    )

    const cancelButton = screen.getByRole('button', { name: /cancel/i })
    fireEvent.click(cancelButton)

    expect(mockOnCancel).toHaveBeenCalledTimes(1)
  })

  it('should apply consistent styling', () => {
    const { container } = render(
      <ProblemEditor
        initialValue="test"
        onSave={mockOnSave}
        onCancel={mockOnCancel}
      />
    )

    // Check side-by-side layout
    const editorContainer = container.querySelector('[class*="grid"]')
    expect(editorContainer).toBeInTheDocument()
  })
})
