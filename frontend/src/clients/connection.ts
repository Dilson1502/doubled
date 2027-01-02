/**
 * @file Keep the WebSocket of the match open, and open it again when it is
 * lost.
 */

import type {ClientAction, ServerEvent} from '../protocol.ts';

/** Hold an action before the connection numbers it. */
type WithoutHeader<T> = T extends unknown ? Omit<T, 'v' | 'id'> : never;
export type ActionBody = WithoutHeader<ClientAction>;

/** Say why the connection does not come back alone. */
export type Ending = 'no_seat' | 'elsewhere' | 'quiet';

/** Announce what happens in the connection. */
export interface Listener {
  /** Send what the server does not remember. */
  readonly onOpen: () => void;
  readonly onEvent: (event: ServerEvent) => void;
  readonly onLost: () => void;
  readonly onEnded: (ending: Ending) => void;
}

const PATH = '/api/v1/play';
const HEARTBEAT_MS = 10_000;
/** Wait this long before coming back, and twice as long each time. */
const FIRST_RETRY_MS = 500;
const LAST_RETRY_MS = 5000;
/** Explain the closing codes that docs/PLAN.md defines. */
const ENDINGS: Readonly<Record<number, Ending>> = {
  4001: 'no_seat',
  4002: 'elsewhere',
  4003: 'quiet',
};

/** Hold one connection with the server, across its interruptions. */
export class Connection {
  private readonly listener: Listener;
  private socket: WebSocket | null = null;
  private heartbeat: ReturnType<typeof setInterval> | undefined;
  private retry: ReturnType<typeof setTimeout> | undefined;
  private attempts = 0;
  private actions = 0;

  /**
   * Create the connection, still closed.
   * @param listener Who receives the events.
   */
  constructor(listener: Listener) {
    this.listener = listener;
  }

  /** Open the connection now, instead of the one that there was. */
  open(): void {
    this.close();
    const url = new URL(PATH, location.href);
    url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
    const socket = new WebSocket(url);
    this.socket = socket;
    socket.onopen = () => {
      this.heartbeat = setInterval(
        () => this.send({type: 'heartbeat'}),
        HEARTBEAT_MS,
      );
      this.listener.onOpen();
    };
    socket.onmessage = (message: MessageEvent<string>) => {
      // Treat the connection as good only when it brings something.
      this.attempts = 0;
      this.listener.onEvent(JSON.parse(message.data) as ServerEvent);
    };
    socket.onclose = ({code}) => {
      this.close();
      const ending = ENDINGS[code];
      if (ending) {
        this.listener.onEnded(ending);
        return;
      }
      const delay = Math.min(
        FIRST_RETRY_MS * 2 ** this.attempts,
        LAST_RETRY_MS,
      );
      this.attempts += 1;
      this.retry = setTimeout(() => this.open(), delay);
      this.listener.onLost();
    };
  }

  /** Close the connection and do not come back alone. */
  close(): void {
    clearInterval(this.heartbeat);
    clearTimeout(this.retry);
    const {socket} = this;
    this.socket = null;
    if (!socket) return;
    // Forget it before closing it, so that it does not open another one.
    socket.onopen = null;
    socket.onmessage = null;
    socket.onclose = null;
    socket.close();
  }

  /**
   * Send an action, unless the connection is lost: it would be too late.
   * @param action The action.
   */
  send(action: ActionBody): void {
    if (this.socket?.readyState !== WebSocket.OPEN) return;
    this.actions += 1;
    const id = String(this.actions);
    this.socket.send(JSON.stringify({v: 1, id, ...action}));
  }
}
