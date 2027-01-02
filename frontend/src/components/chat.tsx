/**
 * @file Write messages and keep the last ones in sight.
 */

import {useEffect, useRef, useState} from 'react';
import type {FormEvent, ReactElement, ReactNode} from 'react';

import {useLanguage} from '../i18n/index.ts';
import type {ActionRejected} from '../protocol.ts';
import {MAX_CHAT_CHARS} from '../services/match.ts';

const ARROW = 'M1 0h2v1h2v1h1v1h1v2H6v1H5v1H3v1H1V5h3V3H1z';

interface FormProps {
  readonly placeholder: string;
  /** Keep the draft, but do not send it now. */
  readonly isClosed?: boolean;
  /** Give the message back when it copies the topic. */
  readonly rejection?: ActionRejected | null;
  readonly onSend: (text: string) => void;
}

/**
 * Draw the field to write a message. Its draft survives a change of language.
 * @return The form.
 */
export function ChatForm({
  placeholder,
  isClosed = false,
  rejection = null,
  onSend,
}: FormProps): ReactElement {
  const {texts} = useLanguage();
  const [draft, setDraft] = useState('');
  const [sent, setSent] = useState('');
  const [known, setKnown] = useState(rejection);
  if (rejection !== known) {
    setKnown(rejection);
    if (rejection?.code === 'quotes_topic' && !draft) setDraft(sent);
  }

  const send = (event: FormEvent) => {
    event.preventDefault();
    const text = draft.trim();
    if (!text || isClosed) return;
    onSend(text);
    setSent(text);
    setDraft('');
  };

  return (
    <form className="chat-form" onSubmit={send}>
      <input
        className="field"
        aria-label={texts.message}
        placeholder={placeholder}
        maxLength={MAX_CHAT_CHARS}
        autoComplete="off"
        enterKeyHint="send"
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
      />
      <button
        type="submit"
        className="send"
        aria-label={texts.send}
        disabled={isClosed}
      >
        <svg
          width="24"
          height="24"
          viewBox="0 0 8 8"
          shapeRendering="crispEdges"
          aria-hidden="true"
        >
          <path d={ARROW} fill="#f4ecd8" />
        </svg>
      </button>
    </form>
  );
}

interface LogProps {
  readonly className: string;
  /** Move to the end when this changes. */
  readonly count: number;
  readonly children: ReactNode;
}

/**
 * Draw a list of messages that follows the last one.
 * @return The list.
 */
export function ChatLog({className, count, children}: LogProps): ReactElement {
  const element = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const list = element.current;
    if (list) list.scrollTop = list.scrollHeight;
  }, [count]);
  return (
    <div
      ref={element}
      className={className}
      role="log"
      // Let the keyboard scroll it.
      tabIndex={0}
    >
      <div className="chat-space" />
      {children}
    </div>
  );
}
