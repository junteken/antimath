import { useState, useEffect } from 'react'

/**
 * useDebounce Hook
 *
 * 값이 변경된 후 지정된 지연 시간이 지난 후에 업데이트되는 디바운스된 값을 반환합니다.
 *
 * @param value - 디바운스할 값 (모든 타입 지원)
 * @param delay - 디바운스 지연 시간 (밀리초), 기본값 300ms
 * @returns 디바운스된 값
 *
 * @example
 * ```tsx
 * const debouncedSearch = useDebounce(searchTerm, 500)
 * // searchTerm이 변경된 후 500ms 후에 debouncedSearch가 업데이트됨
 * ```
 */
export function useDebounce<T>(value: T, delay: number = 300): T {
  const [debouncedValue, setDebouncedValue] = useState<T>(value)

  useEffect(() => {
    // 값을 업데이트할 타이머 설정
    const timer = setTimeout(() => {
      setDebouncedValue(value)
    }, delay)

    // 클린업 함수: 이전 타이머 취소
    return () => {
      clearTimeout(timer)
    }
  }, [value, delay])

  return debouncedValue
}
