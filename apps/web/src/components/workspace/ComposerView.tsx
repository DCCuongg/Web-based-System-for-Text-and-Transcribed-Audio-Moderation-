import { useEffect, useRef, useState, type ChangeEvent, type KeyboardEvent } from 'react';
import {
  ArrowUp,
  Check,
  ChevronDown,
  Maximize2,
  Mic,
  Minimize2,
  Plus,
  ShieldAlert,
  Upload,
} from 'lucide-react';
import { useAuthStore } from '@/store/useAuthStore';
import { useWorkspaceStore } from '@/store/useWorkspaceStore';
import { CONTENT_CONTEXT_OPTIONS, STRATEGY_OPTIONS } from '@/types/domain';

export function ComposerView() {
  const user = useAuthStore((s) => s.user);
  const policies = useWorkspaceStore((s) => s.policies);
  const policyVersion = useWorkspaceStore((s) => s.policyVersion);
  const composer = useWorkspaceStore((s) => s.composer);
  const isBusy = useWorkspaceStore((s) => s.isBusy);

  const updateComposer = useWorkspaceStore((s) => s.updateComposer);
  const submitText = useWorkspaceStore((s) => s.submitText);
  const submitAudio = useWorkspaceStore((s) => s.submitAudio);
  const setActiveView = useWorkspaceStore((s) => s.setActiveView);

  const [text, setText] = useState('');
  const [expanded, setExpanded] = useState(false);
  const [popoverOpen, setPopoverOpen] = useState(false);
  const [strategyOpen, setStrategyOpen] = useState(false);

  const popoverRef = useRef<HTMLDivElement | null>(null);
  const strategyRef = useRef<HTMLDivElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    const onOutside = (e: MouseEvent) => {
      const target = e.target as Node;
      if (popoverRef.current && !popoverRef.current.contains(target)) {
        setPopoverOpen(false);
      }
      if (strategyRef.current && !strategyRef.current.contains(target)) {
        setStrategyOpen(false);
      }
    };
    document.addEventListener('mousedown', onOutside);
    return () => document.removeEventListener('mousedown', onOutside);
  }, []);

  const firstName = user?.fullName.trim().split(/\s+/).pop() || 'bạn';
  const activeContextLabel =
    CONTENT_CONTEXT_OPTIONS.find((opt) => opt.value === composer.contextType)?.label ?? 'Bài đăng MXH';
  const activeStrategyLabel =
    STRATEGY_OPTIONS.find((opt) => opt.value === composer.strategyName)?.label ?? 'Chain-of-Thought: Cao';

  const handleSend = async () => {
    if (!text.trim() || isBusy) return;
    const ok = await submitText(text);
    if (ok) setText('');
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      void handleSend();
    }
  };

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    await submitAudio(file);
  };

  return (
    <div className="flex h-full flex-col items-center justify-center px-6 py-10">
      <div className="w-full max-w-3xl">
        <div className="mb-7 text-center">
          <h1 className="text-4xl font-semibold tracking-tight text-slate-900">
            Chào, {firstName}!
          </h1>
          <button
            type="button"
            onClick={() => setActiveView('policies')}
            className="mt-3 inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-1 text-xs font-medium text-slate-600 shadow-sm transition hover:bg-slate-50"
          >
            <ShieldAlert className="h-3.5 w-3.5 text-blue-600" />
            <span>
              {policies.length > 0
                ? `${policies.length} điều khoản luật Việt Nam (${policyVersion})`
                : `Thư viện luật Việt Nam (${policyVersion})`}
            </span>
          </button>
        </div>

        {/* Composer Card */}
        <div className="relative rounded-3xl bg-white p-4 shadow-composer">
          {composer.inputMode === 'text' ? (
            <>
              <div className="relative">
                <textarea
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  onKeyDown={handleKeyDown}
                  rows={expanded ? 9 : 4}
                  placeholder="Nhập văn bản cần đối chiếu pháp luật Việt Nam..."
                  className="w-full resize-none bg-transparent pr-9 text-[15px] leading-relaxed text-slate-900 placeholder:text-slate-400 outline-none"
                />
                <button
                  type="button"
                  onClick={() => setExpanded((v) => !v)}
                  className="absolute top-0.5 right-0 rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
                  title={expanded ? 'Thu gọn ô nhập' : 'Mở rộng ô nhập'}
                >
                  {expanded ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
                </button>
              </div>
              <div className="mt-1 flex justify-end text-[11px] text-slate-400">
                Ctrl + Enter để gửi
              </div>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-slate-50/60 px-6 py-9 text-center">
              <Upload className="mb-2 h-7 w-7 text-blue-600" />
              <p className="text-sm font-medium text-slate-800">
                Tải tệp âm thanh để chuyển văn bản (STT) & kiểm duyệt
              </p>
              <p className="mt-1 text-xs text-slate-500">Hỗ trợ MP3, WAV, M4A, OGG, FLAC, WEBM (tối đa 50MB)</p>
              <button
                type="button"
                disabled={isBusy}
                onClick={() => fileInputRef.current?.click()}
                className="mt-4 rounded-full bg-slate-900 px-4 py-2 text-xs font-medium text-white transition hover:bg-slate-800 disabled:opacity-60"
              >
                Chọn tệp âm thanh
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept=".mp3,.wav,.m4a,.ogg,.flac,.webm,audio/*"
                className="hidden"
                onChange={(e) => void handleFileChange(e)}
              />
            </div>
          )}

          {/* Toolbar */}
          <div className="mt-2 flex items-center justify-between gap-2 pt-2">
            <div className="relative flex items-center gap-2" ref={popoverRef}>
              <button
                type="button"
                onClick={() => setPopoverOpen((v) => !v)}
                className="flex h-8 w-8 items-center justify-center rounded-full text-slate-600 transition hover:bg-slate-100"
                title="Chọn ngữ cảnh nội dung"
              >
                <Plus className="h-4 w-4" />
              </button>

              <button
                type="button"
                onClick={() => setPopoverOpen((v) => !v)}
                className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700 transition hover:bg-slate-200/80"
              >
                {activeContextLabel}
              </button>

              {popoverOpen && (
                <div className="absolute bottom-11 left-0 z-30 w-64 rounded-2xl bg-white p-2 shadow-popover">
                  <div className="px-2.5 pt-1 pb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                    Ngữ cảnh nội dung
                  </div>
                  <div className="space-y-0.5">
                    {CONTENT_CONTEXT_OPTIONS.map((opt) => {
                      const active = composer.contextType === opt.value;
                      return (
                        <button
                          key={opt.value}
                          type="button"
                          onClick={() => updateComposer({ contextType: opt.value })}
                          className={`flex w-full items-center justify-between rounded-xl px-2.5 py-2 text-left text-xs font-medium transition ${
                            active ? 'bg-blue-50 text-blue-700' : 'text-slate-700 hover:bg-slate-100'
                          }`}
                        >
                          <span>{opt.label}</span>
                          {active && <Check className="h-3.5 w-3.5 text-blue-600" />}
                        </button>
                      );
                    })}
                  </div>
                  <div className="my-2 border-t border-slate-100" />
                  <label className="flex cursor-pointer items-center justify-between rounded-xl px-2.5 py-1.5 text-xs text-slate-700 hover:bg-slate-50">
                    <span>Che mờ PII (mask_pii)</span>
                    <input
                      type="checkbox"
                      checked={composer.redactPii}
                      onChange={(e) => updateComposer({ redactPii: e.target.checked })}
                      className="h-3.5 w-3.5 accent-blue-600"
                    />
                  </label>
                  <label className="flex cursor-pointer items-center justify-between rounded-xl px-2.5 py-1.5 text-xs text-slate-700 hover:bg-slate-50">
                    <span>Tự động chạy khi thêm</span>
                    <input
                      type="checkbox"
                      checked={composer.autoRun}
                      onChange={(e) => updateComposer({ autoRun: e.target.checked })}
                      className="h-3.5 w-3.5 accent-blue-600"
                    />
                  </label>
                </div>
              )}
            </div>

            <div className="flex items-center gap-1.5">
              {/* Strategy Selector */}
              <div className="relative" ref={strategyRef}>
                <button
                  type="button"
                  onClick={() => setStrategyOpen((v) => !v)}
                  className="inline-flex items-center gap-1 rounded-full px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100"
                >
                  <span>{activeStrategyLabel}</span>
                  <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
                </button>
                {strategyOpen && (
                  <div className="absolute right-0 bottom-10 z-30 w-52 rounded-2xl bg-white p-1.5 shadow-popover">
                    {STRATEGY_OPTIONS.map((opt) => (
                      <button
                        key={opt.value}
                        type="button"
                        onClick={() => {
                          updateComposer({ strategyName: opt.value });
                          setStrategyOpen(false);
                        }}
                        className={`flex w-full items-center justify-between rounded-xl px-3 py-2 text-left text-xs font-medium ${
                          composer.strategyName === opt.value
                            ? 'bg-blue-50 text-blue-700'
                            : 'text-slate-700 hover:bg-slate-100'
                        }`}
                      >
                        <span>{opt.label}</span>
                        {composer.strategyName === opt.value && <Check className="h-3.5 w-3.5" />}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <button
                type="button"
                onClick={() => updateComposer({ inputMode: 'audio' })}
                className="flex h-8 w-8 items-center justify-center rounded-full text-slate-500 transition hover:bg-slate-100 hover:text-slate-800"
                title="Chuyển sang âm thanh (STT)"
              >
                <Mic className="h-4 w-4" />
              </button>

              {composer.inputMode === 'text' && (
                <button
                  type="button"
                  disabled={!text.trim() || isBusy}
                  onClick={() => void handleSend()}
                  className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-900 text-white transition hover:bg-slate-800 disabled:bg-slate-200 disabled:text-slate-400"
                  title="Gửi kiểm duyệt"
                >
                  <ArrowUp className="h-4 w-4" />
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Mode Toggle */}
        <div className="mt-5 flex justify-center">
          <div className="inline-flex rounded-full border border-slate-200 bg-white p-1 shadow-sm">
            <button
              type="button"
              onClick={() => updateComposer({ inputMode: 'text' })}
              className={`rounded-full px-4 py-1.5 text-xs font-medium transition ${
                composer.inputMode === 'text'
                  ? 'bg-[#EEF3FA] text-slate-900'
                  : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              Văn bản
            </button>
            <button
              type="button"
              onClick={() => updateComposer({ inputMode: 'audio' })}
              className={`rounded-full px-4 py-1.5 text-xs font-medium transition ${
                composer.inputMode === 'audio'
                  ? 'bg-[#EEF3FA] text-slate-900'
                  : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              Âm thanh (STT)
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
