// web/apps/web/src/components/FileButton.test.tsx
// 그림 올리기의 단추(F37): 기본 파일 칸을 숨기고 단추 글로 고르며, 올리는 동안 고른 파일의 이름을 보인다.

import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { FileButton } from './FileButton';

describe('그림 올리기의 단추', () => {
  it('단추 글이 파일 칸의 이름이고, 고른 파일을 넘긴 뒤 칸을 비운다', async () => {
    const onFiles = vi.fn();
    render(<FileButton text="그림 더하기" accept="image/png" busy={false} multiple onFiles={onFiles} />);

    const input = screen.getByLabelText('그림 더하기');
    expect(input).toHaveClass('visually-hidden');
    const file = new File(['png'], 'face.png', { type: 'image/png' });
    await userEvent.upload(input, file);

    expect(onFiles).toHaveBeenCalledWith([file]);
    expect(input).toHaveValue('');
  });

  it('올리는 동안에는 누르지 못하고 고른 파일의 이름을 보인다', async () => {
    const { rerender } = render(<FileButton text="그림 올리기" accept="image/png" busy={false} onFiles={() => undefined} />);
    await userEvent.upload(screen.getByLabelText('그림 올리기'), new File(['png'], 'night.png', { type: 'image/png' }));

    rerender(<FileButton text="그림 올리기" accept="image/png" busy onFiles={() => undefined} />);

    expect(screen.getByLabelText('그림 올리기')).toBeDisabled();
    expect(screen.getByText('올리는 중: night.png')).toBeInTheDocument();
  });
});
