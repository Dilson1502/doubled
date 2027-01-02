/**
 * @file Walk through the station, repair and find people to talk to.
 */

import {useState} from 'react';
import type {ReactElement} from 'react';

import {Bar} from '../components/bar.tsx';
import {Button} from '../components/button.tsx';
import {Clock} from '../components/clock.tsx';
import {Lives} from '../components/lives.tsx';
import {RepairButton} from '../components/repair_button.tsx';
import {Stage} from '../components/stage.tsx';
import {COUNTDOWN_MS, useNow} from '../components/use_now.ts';
import {useLanguage} from '../i18n/index.ts';
import type {Texts} from '../i18n/index.ts';
import type {Room, Station} from '../protocol.ts';
import type {ActionBody, MatchState} from '../services/game.ts';
import {
  findCharacter,
  getOwnZone,
  getRepairStep,
  isRepairing,
  listCompanions,
} from '../services/match.ts';
import type {Person} from '../services/match.ts';

const ROOMS: ReadonlyArray<Room> = [
  'laboratory',
  'kitchen',
  'engines',
  'storage',
];
const PERCENT = 100;

/**
 * Say who is in the same room.
 * @param people The others.
 * @param texts Texts of the page.
 * @return The sentence.
 */
function describeCompany(people: ReadonlyArray<Person>, texts: Texts): string {
  const [first, second] = people;
  if (!first) return texts.nobodyHere;
  if (!second) return texts.aloneWith(first.name);
  return people.length === 2
    ? texts.withTwo(first.name, second.name)
    : texts.withMore(first.name, second.name);
}

/**
 * Choose the news that matter most now.
 * @param match State of the match.
 * @param texts Texts of the page.
 * @return The sentence, or null.
 */
function pickNews(match: MatchState, texts: Texts): string | null {
  const {clue, votes, room_repair: repair} = match.view;
  if (match.rejection) return texts.rejections[match.rejection.code];
  const step = getRepairStep(match);
  const [asking] = repair?.characters ?? [];
  if (step === 'help' && asking) {
    return texts.asksForHelp(findCharacter(match, asking).name);
  }
  if (step === 'wait') return texts.waitHere;
  if (match.sabotaged) return texts.sabotaged(texts.zones[match.sabotaged]);
  if (!clue) return null;
  const zone = texts.zones[clue];
  return votes.includes('ai')
    ? texts.clueAi(zone)
    : texts.clueElimination(zone);
}

interface Props {
  readonly station: Station;
  readonly match: MatchState;
  readonly maxLives: number;
  readonly onAct: (action: ActionBody) => void;
  readonly onTalk: () => void;
}

/**
 * Draw the map with its two panels.
 * @return The screen.
 */
export function MapScreen({
  station,
  match,
  maxLives,
  onAct,
  onTalk,
}: Props): ReactElement {
  const {texts} = useLanguage();
  const now = useNow(COUNTDOWN_MS);
  const [hasAsked, setAsked] = useState(false);
  const {view} = match;
  const zone = getOwnZone(match, station, now);
  const people = listCompanions(match, station, now);
  const progress = Math.min(1, view.repairs / view.repairs_goal);
  const news = pickNews(match, texts);

  return (
    <main className="map">
      <div className="map-top">
        <Bar>
          <span className="map-round">
            {texts.round(view.round, view.rounds)}
          </span>
          <Clock match={match} />
        </Bar>
        <div className="map-status">
          <Lives lives={view.own.lives} max={maxLives} />
          <div
            className="meter"
            role="progressbar"
            aria-label={texts.repairs}
            aria-valuemin={0}
            aria-valuemax={view.repairs_goal}
            aria-valuenow={view.repairs}
          >
            <div style={{width: `${progress * PERCENT}%`}} />
          </div>
          <span>{texts.repairsDone(view.repairs, view.repairs_goal)}</span>
        </div>
      </div>
      <div className="map-middle">
        <Stage
          station={station}
          match={match}
          onWalk={(to) => onAct({type: 'move', to})}
        />
        <p className={news ? 'news' : 'news is-empty'} role="status">
          {news}
        </p>
      </div>
      <div className="map-bottom">
        <div className="map-place">
          <h1>{texts.zones[zone]}</h1>
          <span aria-live="polite">{describeCompany(people, texts)}</span>
        </div>
        <div className="pair">
          <Button isSmall isDisabled={people.length === 0} onPress={onTalk}>
            {texts.talk}
          </Button>
          {zone === 'hallway' ? (
            <Button
              tone="danger"
              isSmall
              isDisabled={hasAsked}
              onPress={() => {
                setAsked(true);
                onAct({type: 'request_meeting'});
              }}
            >
              {hasAsked ? texts.meetingAsked : texts.meeting}
            </Button>
          ) : (
            <RepairButton station={station} match={match} onAct={onAct} />
          )}
          {view.own.can_act && zone !== 'hallway' && (
            <Button
              tone="outline"
              isSmall
              isWide
              isDisabled={isRepairing(match, view.own.character)}
              onPress={() => onAct({type: 'sabotage'})}
            >
              {texts.sabotage}
            </Button>
          )}
        </div>
        <div className="shortcuts">
          {ROOMS.map((room) => (
            <button
              key={room}
              type="button"
              aria-pressed={room === zone}
              onClick={() => onAct({type: 'move', to: station.stops[room]})}
            >
              {texts.zones[room]}
            </button>
          ))}
        </div>
      </div>
    </main>
  );
}
