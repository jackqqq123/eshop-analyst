/** 异步加载态 / 错误态展示 */

export function AsyncState({ msg, error }: { msg: string; error?: boolean }) {
  return (
    <div className="flex items-center justify-center py-24 text-[13px]">
      {error ? (
        <span className="inline-flex items-center gap-1.5 text-neg">
          <span className="w-1.5 h-1.5 rounded-full bg-neg inline-block" />
          {msg}
        </span>
      ) : (
        <span className="text-ink-3">{msg}</span>
      )}
    </div>
  );
}
