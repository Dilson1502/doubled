/**
 * @file Ask the four questions that teach the AI to write like the player.
 */

import {useState} from 'react';
import type {FormEvent, ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {Problem} from '../protocol.ts';
import {MAX_ANSWER_CHARS} from '../services/match.ts';

interface Props {
  readonly problem: Problem | null;
  readonly onSend: (answers: ReadonlyArray<string>) => void;
}

/**
 * Draw one question at a time. The answers survive a change of language.
 * @return The screen.
 */
export function Interview({problem, onSend}: Props): ReactElement {
  const {texts} = useLanguage();
  const [answers, setAnswers] = useState<ReadonlyArray<string>>(
    texts.questions.map(() => ''),
  );
  const [current, setCurrent] = useState(0);
  const total = texts.questions.length;
  const answer = answers[current] ?? '';

  const goOn = (event: FormEvent) => {
    event.preventDefault();
    if (!answer.trim()) return;
    if (current + 1 < total) setCurrent(current + 1);
    else onSend(answers.map((text) => text.trim()));
  };
  const goBack = () => setCurrent(current - 1);

  return (
    <Screen onBack={current > 0 ? goBack : undefined}>
      <div
        className="progress"
        role="img"
        aria-label={texts.questionOf(current + 1, total)}
      >
        {texts.questions.map((_, i) => (
          <div key={i} className={i <= current ? 'is-done' : ''} />
        ))}
      </div>
      <div className="speech">
        <Character color="ai" size={80} face="ai" />
        <p>{texts.aiIntroduction}</p>
      </div>
      <h1 className="title title-question">{texts.questions[current]}</h1>
      <form className="stack-20" onSubmit={goOn}>
        <label className="labeled">
          <span>{texts.writeAsInChat}</span>
          <textarea
            className="field"
            maxLength={MAX_ANSWER_CHARS}
            value={answer}
            onChange={(event) =>
              setAnswers(answers.with(current, event.target.value))
            }
          />
        </label>
        <p className="hint">{texts.interviewHint}</p>
        {problem && (
          <p className="alert" role="alert">
            {texts.problems[problem.code]}
          </p>
        )}
        <Button isSubmit isDisabled={!answer.trim()}>
          {texts.next}
        </Button>
      </form>
    </Screen>
  );
}
