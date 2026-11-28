export default function StartButton({ onClick, ref, children = 'Start Drishti' }) {
  return (
    <button
      ref={ref}
      type="button"
      onClick={onClick}
      className="mx-auto flex size-52 cursor-pointer items-center justify-center rounded-full bg-accent p-4 text-center text-3xl font-bold text-bg"
    >
      {children}
    </button>
  )
}
