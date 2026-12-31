/**
 * @file Explain what happens with the texts before asking for a name.
 */

import {useState} from 'react';
import type {FormEvent, ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Character} from '../components/character.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import type {ModelProvider, Problem} from '../protocol.ts';
import {MAX_NAME_CHARS} from '../services/match.ts';

/**
 * Draw what happens with the texts of the players.
 * @return The explanation.
 */
function DataNotice({
  provider,
}: {
  readonly provider: ModelProvider;
}): ReactElement {
  const {texts} = useLanguage();
  return (
    <>
      <div className="speech">
        <Character color="ai" size={72} face="ai" />
        <p>{texts.noticeAi}</p>
      </div>
      <section className="data">
        <h2 className="subtitle">{texts.dataTitle}</h2>
        <p>{texts.dataSent}</p>
        <p className="model">
          {texts.dataProvider(provider.name, provider.model)}
        </p>
        <p>{texts.dataDeleted}</p>
        {provider.may_train ? (
          <p className="is-main">{texts.dataTrained}</p>
        ) : (
          <p>{texts.dataKept}</p>
        )}
        <p>{texts.dataPrivate}</p>
      </section>
    </>
  );
}

interface NoticeProps {
  readonly provider: ModelProvider;
  readonly problem: Problem | null;
  readonly onAccept: (name: string) => void;
  readonly onBack: () => void;
}

/**
 * Draw the notice, the name and the acceptance.
 * @return The screen.
 */
export function Notice({
  provider,
  problem,
  onAccept,
  onBack,
}: NoticeProps): ReactElement {
  const {texts} = useLanguage();
  const [name, setName] = useState('');
  const [hasAccepted, setAccepted] = useState(false);
  const canContinue = hasAccepted && name.trim() !== '';

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (canContinue) onAccept(name.trim());
  };

  return (
    <Screen isTight onBack={onBack}>
      <h1 className="title title-20">{texts.noticeTitle}</h1>
      <DataNotice provider={provider} />
      <form className="stack-12" onSubmit={submit}>
        <label className="labeled">
          <span>{texts.yourName}</span>
          <input
            className="field"
            maxLength={MAX_NAME_CHARS}
            autoComplete="off"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </label>
        <label className="check">
          <input
            type="checkbox"
            checked={hasAccepted}
            onChange={(event) => setAccepted(event.target.checked)}
          />
          <span>{texts.accept}</span>
        </label>
        {problem && (
          <p className="alert" role="alert">
            {texts.problems[problem.code]}
          </p>
        )}
        <Button isSubmit isDisabled={!canContinue}>
          {texts.continue}
        </Button>
      </form>
    </Screen>
  );
}

/**
 * Draw the same explanation from the help, without asking for anything.
 * @return The screen.
 */
export function Privacy({
  provider,
  onClose,
}: {
  readonly provider: ModelProvider;
  readonly onClose: () => void;
}): ReactElement {
  const {texts} = useLanguage();
  return (
    <Screen>
      <h1 className="title title-17">{texts.privacy}</h1>
      <DataNotice provider={provider} />
      <Button onPress={onClose}>{texts.back}</Button>
    </Screen>
  );
}
