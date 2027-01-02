/**
 * @file Test the screens with the simulated game.
 */

import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from '@testing-library/react';
import {afterEach, beforeEach, expect, test, vi} from 'vitest';

import {App} from '../src/app.tsx';
import {ChatForm} from '../src/components/chat.tsx';
import {EN} from '../src/i18n/en.ts';
import {ES} from '../src/i18n/es.ts';
import {setLanguage} from '../src/i18n/index.ts';
import type {ActionRejected} from '../src/protocol.ts';
import {SimulatedGame} from '../src/simulation/game.ts';
import {SCENES} from '../src/simulation/scenes.ts';
import type {SceneName} from '../src/simulation/scenes.ts';
import {Start} from '../src/start.tsx';
import {PROVIDER, STATION} from './station.ts';

beforeEach(() => {
  setLanguage('es');
  history.replaceState(null, '', '/');
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

/**
 * Press the button with a name.
 * @param name Its text.
 */
function press(name: string): void {
  fireEvent.click(screen.getByRole('button', {name}));
}

/**
 * Write in the field with a name.
 * @param name Its label.
 * @param value What to write.
 */
function write(name: string, value: string): void {
  fireEvent.change(screen.getByLabelText(name), {target: {value}});
}

/**
 * Open one screen.
 * @param name Name of the screen.
 * @return The game behind it.
 */
function openScene(name: SceneName): SimulatedGame {
  const game = new SimulatedGame(STATION, name);
  vi.spyOn(game, 'act');
  render(
    <App
      provider={PROVIDER}
      game={game}
      startsTalking={name.startsWith('encounter')}
    />,
  );
  return game;
}

/**
 * Answer like a server that does not know this browser.
 * @param provider Who receives the texts.
 */
function prepareServer(provider = PROVIDER): void {
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.endsWith('/station')) return Response.json(STATION);
    if (url.endsWith('/model-provider')) return Response.json(provider);
    return Response.json({code: 'no_session', quota: null}, {status: 401});
  });
}

test('the page waits for the station and then opens', async () => {
  prepareServer();
  render(<Start />);
  screen.getByText(ES.connecting);
  await screen.findByText(ES.motto);
});

test('the page says when the server does not answer', async () => {
  vi.stubGlobal('fetch', async () => new Response('', {status: 503}));
  render(<Start />);
  await screen.findByText(ES.stationUnavailable);
});

test('the page opens alone when the server comes back', async () => {
  vi.useFakeTimers({shouldAdvanceTime: true, advanceTimeDelta: 200});
  vi.stubGlobal('fetch', async () => new Response('', {status: 503}));
  render(<Start />);
  await screen.findByText(ES.stationUnavailable);
  prepareServer();
  await vi.advanceTimersByTimeAsync(2000);
  await screen.findByText(ES.motto);
});

test('a link of a room asks for the name at once', async () => {
  prepareServer();
  history.replaceState(null, '', '/#join=simulated-room');
  render(<Start />);
  await screen.findByText(ES.noticeTitle);
});

test.each([ES, EN])(
  'the notice says if the provider may train',
  async (texts) => {
    prepareServer({...PROVIDER, may_train: true});
    history.replaceState(null, '', '/#join=simulated-room');
    setLanguage(texts === ES ? 'es' : 'en');
    render(<Start />);
    await screen.findByText(texts.dataTrained);
    screen.getByText(texts.dataProvider('example', 'example/one'));
    expect(screen.queryByText(texts.dataKept)).toBeNull();
  },
);

test('the notice does not mention a training that is off', async () => {
  prepareServer();
  history.replaceState(null, '', '/#join=simulated-room');
  render(<Start />);
  await screen.findByText(ES.dataKept);
  expect(screen.queryByText(ES.dataTrained)).toBeNull();
});

test('the texts have the same keys in both languages', () => {
  expect(Object.keys(EN)).toEqual(Object.keys(ES));
});

test.each(Object.keys(SCENES) as SceneName[])(
  'the screen %s works in both languages',
  (name) => {
    // Stop the clock, so that both readings show the same time.
    vi.useFakeTimers({toFake: ['Date']});
    openScene(name);
    const read = () => document.body.textContent;
    const spanish = read();
    press('English');
    expect(read()).not.toBe(spanish);
    expect(document.documentElement.lang).toBe('en');
    press('Español');
    expect(read()).toBe(spanish);
  },
);

test('a player goes from the first screen to the waiting room', () => {
  render(<App provider={PROVIDER} game={new SimulatedGame(STATION)} />);
  press(ES.createRoom);
  press(ES.save);
  const next = screen.getByRole('button', {name: ES.continue});
  expect(next).toHaveProperty('disabled', true);
  write(ES.yourName, 'Ana');
  expect(next).toHaveProperty('disabled', true);
  fireEvent.click(screen.getByRole('checkbox'));
  fireEvent.click(next);
  for (const question of ES.questions) {
    screen.getByText(question);
    write(ES.writeAsInChat, 'nada');
    press(ES.next);
  }
  screen.getByText(ES.lobbyTitle);
});

test('without AI there is no interview', () => {
  render(<App provider={PROVIDER} game={new SimulatedGame(STATION)} />);
  press(ES.createRoom);
  press(ES.withoutAi);
  press(ES.save);
  write(ES.yourName, 'Ana');
  fireEvent.click(screen.getByRole('checkbox'));
  press(ES.continue);
  screen.getByText(ES.lobbyTitle);
});

test('the lives follow the AI until the host chooses them', () => {
  render(<App provider={PROVIDER} game={new SimulatedGame(STATION)} />);
  press(ES.createRoom);
  const isChosen = (n: number) =>
    screen
      .getByRole('button', {name: `${ES.livesPerPlayer}: ${n}`})
      .getAttribute('aria-pressed') === 'true';
  expect(isChosen(2)).toBe(true);
  press(ES.withoutAi);
  expect(isChosen(1)).toBe(true);
  press(`${ES.livesPerPlayer}: 3`);
  press(ES.withAi);
  expect(isChosen(3)).toBe(true);
});

test('a wrong code explains the problem', () => {
  render(<App provider={PROVIDER} game={new SimulatedGame(STATION)} />);
  write(ES.roomCode, 'nope!');
  press(ES.join);
  write(ES.yourName, 'Ana');
  fireEvent.click(screen.getByRole('checkbox'));
  press(ES.continue);
  screen.getByText(ES.problems.room_not_found);
});

test('the language and the help keep the draft of a message', () => {
  openScene('meeting');
  write(ES.message, 'fue beto');
  press('English');
  press(EN.openHelp);
  screen.getByText(EN.helpTitle);
  press(EN.backToGame);
  expect(screen.getByLabelText(EN.message)).toHaveProperty('value', 'fue beto');
});

test('a message goes to the chat and the draft goes away', () => {
  openScene('meeting');
  write(ES.message, 'fue beto');
  press(ES.send);
  within(screen.getByRole('log')).getByText('fue beto');
  expect(screen.getByLabelText(ES.message)).toHaveProperty('value', '');
});

test('nobody can be accused of both things', () => {
  const game = openScene('vote');
  const [impostor, ai] = screen.getAllByRole('button', {name: 'Nico'});
  if (!impostor || !ai) throw new Error('There are not two panels');
  fireEvent.click(impostor);
  fireEvent.click(ai);
  press(ES.confirm);
  expect(game.act).toHaveBeenCalledWith({
    type: 'vote',
    impostor: null,
    ai: 'c3',
  });
  expect(impostor.getAttribute('aria-pressed')).toBe('false');
});

test('a match with only the AI asks one question', () => {
  const game = new SimulatedGame(STATION, 'role_only_ai');
  render(<App provider={PROVIDER} game={game} />);
  expect(screen.queryByText(ES.impostorDoes)).toBeNull();
  screen.getByText(ES.crewGoalAi(3));
});

test('only the impostor sees the actions of the impostor', () => {
  openScene('encounter');
  expect(screen.queryByText(ES.sabotage)).toBeNull();
  expect(screen.queryByText(ES.eliminate)).toBeNull();
  cleanup();
  openScene('encounter_impostor');
  press(ES.sabotage);
  screen.getByText(ES.actionUsed);
});

test('a replaced player cannot write', () => {
  openScene('replaced');
  expect(screen.queryByRole('textbox')).toBeNull();
  screen.getByText(ES.asAi('Dani'));
});

test('the map answers to the arrow keys', () => {
  const game = openScene('map');
  const map = screen.getByRole('button', {name: ES.mapLabel});
  fireEvent.keyDown(map, {key: 'ArrowDown'});
  expect(game.act).toHaveBeenCalledWith({type: 'move', to: {x: 11, y: 4}});
});

test('the connection comes back to the same screen', () => {
  const game = openScene('offline');
  screen.getByText(ES.offlineTitle);
  act(() => game.reconnect());
  expect(screen.queryByText(ES.offlineTitle)).toBeNull();
});

test('leaving the match asks twice', () => {
  openScene('map');
  press(ES.openHelp);
  press(ES.leaveGame);
  press(ES.leaveForSure);
  screen.getByText(ES.motto);
});

test('nobody can talk after the 30 seconds of a conversation', () => {
  const now = Date.now();
  const game = new SimulatedGame(STATION, 'encounter');
  const state = game.getState();
  if (!state.match) throw new Error('There is no match');
  const view = {...state.match.view, encounter_ends_at_ms: now - 1000};
  const over = {...state, match: {...state.match, view}};
  const frozen = {...game, getState: () => over, act: vi.fn()};
  render(<App provider={PROVIDER} game={frozen} startsTalking />);
  screen.getByText(ES.encounterOver);
  expect(screen.getByRole('timer').textContent).toBe('0:00');
  expect(screen.getByRole('button', {name: ES.send})).toHaveProperty(
    'disabled',
    true,
  );
});

test('the page says when the game is open somewhere else', () => {
  const game = openScene('elsewhere');
  screen.getByText(ES.elsewhereTitle);
  press(ES.playHere);
  expect(game.getState().link).toBe('open');
  expect(screen.queryByText(ES.elsewhereTitle)).toBeNull();
});

test('a player answers the topic with the name of a friend', () => {
  const game = openScene('topic');
  const button = screen.getByRole('button', {name: ES.confirm});
  expect(button).toHaveProperty('disabled', true);
  fireEvent.click(screen.getByRole('button', {name: 'Nico'}));
  press(ES.confirm);
  expect(game.act).toHaveBeenCalledWith({type: 'answer_topic', named: 'c3'});
  screen.getByText(ES.done);
});

test('only the impostor reads that the topic is different', () => {
  openScene('topic');
  screen.getByText(ES.topicOfGroup);
  cleanup();
  openScene('topic_other');
  screen.getByText(ES.topicIsDifferent);
  cleanup();
  openScene('topic_same');
  screen.getByText(ES.topicIsSame);
});

test('the guess of a replaced player stays in the page', () => {
  const game = openScene('topic_replaced');
  fireEvent.click(screen.getByRole('button', {name: 'Nico'}));
  expect(game.act).not.toHaveBeenCalledWith(
    expect.objectContaining({type: 'answer_topic'}),
  );
});

test('a player helps, or says no to whoever asks for a repair', () => {
  const game = openScene('encounter_invited');
  press(ES.notNow);
  expect(screen.queryByText(ES.takesTwo)).toBeNull();
  press(ES.help);
  expect(game.act).toHaveBeenCalledWith({type: 'repair'});
});

test('the impostor cannot act during a repair', () => {
  openScene('encounter_repair_impostor');
  screen.getByText(ES.noActionInRepair);
  for (const name of [ES.sabotage, ES.eliminate]) {
    expect(screen.getByRole('button', {name})).toHaveProperty('disabled', true);
  }
});

test('a message that copies the topic comes back to the field', () => {
  const draw = (rejection: ActionRejected | null) => (
    <ChatForm placeholder="" rejection={rejection} onSend={vi.fn()} />
  );
  const {rerender} = render(draw(null));
  write(ES.message, 'llega tarde a su propia boda');
  press(ES.send);
  expect(screen.queryByDisplayValue('llega tarde a su propia boda')).toBeNull();
  rerender(
    draw({
      v: 1,
      gen: 1,
      n: 1,
      type: 'rejected',
      action: null,
      code: 'quotes_topic',
    }),
  );
  screen.getByDisplayValue('llega tarde a su propia boda');
});

test('the end shows the topic of each round', () => {
  openScene('ending_crew');
  press(ES.seeTopics);
  screen.getByText(ES.roundNumber(1));
  screen.getByText(ES.namedNobody);
});

test.each(['closing', 'closing_map'] as const)(
  'one button ends the notice of a quiet room in %s',
  (name) => {
    vi.useFakeTimers({toFake: ['Date'], now: 0});
    const game = openScene(name);
    screen.getByText('2:00');
    // Keep the notice over the help too.
    press(ES.openHelp);
    press(ES.stay);
    expect(game.act).toHaveBeenCalledWith({type: 'stay'});
    expect(screen.queryByText(ES.roomIsQuiet)).toBeNull();
  },
);

test('the first screen explains that the room closed', () => {
  openScene('closed');
  screen.getByText(ES.roomClosed);
  press(ES.createRoom);
  press(ES.back);
  expect(screen.queryByText(ES.roomClosed)).toBeNull();
});
