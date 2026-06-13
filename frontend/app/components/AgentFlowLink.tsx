"use client";

interface Props {
  onClick: () => void;
  disabled?: boolean;
  className?: string;
}

export default function AgentFlowLink({
  onClick,
  disabled = false,
  className = "",
}: Props) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`text-xs text-indigo-600 hover:text-indigo-800 hover:underline disabled:text-gray-300 disabled:no-underline disabled:cursor-not-allowed ${className}`}
    >
      View agent pipeline →
    </button>
  );
}
