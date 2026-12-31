/**
 * @file Explain the game: a manual of short pages and the videos.
 */

import {useEffect, useState} from 'react';
import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Logo} from '../components/logo.tsx';
import {Row} from '../components/row.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';
import {PICTURES} from './drawings.tsx';
import type {PageName} from './drawings.tsx';
import {VideoPicker, VideoScreen} from './player.tsx';
import type {Video} from './videos.ts';

const PAGES = Object.keys(PICTURES) as readonly PageName[];

interface Props {
  readonly onClose: () => void;
}

/**
 * Draw one page of the manual.
 * @return The screen.
 */
function Page({
  name,
  onOpen,
}: {
  readonly name: PageName;
  /** Open another page, or the contents without a name. */
  readonly onOpen: (name?: PageName) => void;
}): ReactElement {
  const {texts} = useLanguage();
  const place = PAGES.indexOf(name);
  const next = PAGES[place + 1];
  const Picture = PICTURES[name];
  const {title, points} = texts.manualPages[name];

  useEffect(() => {
    // Show the title first in the phones where a page does not fit.
    document.documentElement.scrollTop = 0;
  }, [name]);

  return (
    <Screen
      left={
        <>
          <button
            type="button"
            className="manual-back"
            onClick={() => onOpen()}
          >
            {texts.contents}
          </button>
          <span>
            {place + 1}/{PAGES.length}
          </span>
        </>
      }
    >
      <h1 className="title title-18" aria-live="polite">
        {title}
      </h1>
      <div className="picture" aria-hidden="true">
        <Picture />
      </div>
      <ul className="manual-points">
        {points.map((point) => (
          <li key={point}>{point}</li>
        ))}
      </ul>
      <div className="pair">
        <Button isSmall tone="second" onPress={() => onOpen(PAGES[place - 1])}>
          {texts.previous}
        </Button>
        <Button isSmall onPress={() => onOpen(next)}>
          {next ? texts.next : texts.done}
        </Button>
      </div>
    </Screen>
  );
}

/**
 * Draw the manual, which starts with its contents.
 * @return The screen.
 */
export function Manual({onClose}: Props): ReactElement {
  const {texts} = useLanguage();
  const [page, setPage] = useState<PageName>();
  const [video, setVideo] = useState<Video['id']>();
  if (page) return <Page name={page} onOpen={setPage} />;
  if (video) {
    return (
      <VideoScreen
        first={video}
        backLabel={texts.contents}
        onBack={() => setVideo(undefined)}
      />
    );
  }
  return (
    <Screen
      isTight
      left={
        <div className="small-logo">
          <Logo />
        </div>
      }
    >
      <h1 className="title title-22">{texts.manualTitle}</h1>
      <p>{texts.manualIntroduction}</p>
      <div className="stack-8">
        {PAGES.map((name) => (
          <Row
            key={name}
            label={texts.manualPages[name].title}
            onPress={() => setPage(name)}
          />
        ))}
      </div>
      <section className="stack-8">
        <h2 className="subtitle">{texts.videos}</h2>
        <VideoPicker onChoose={setVideo} />
      </section>
      <Button onPress={onClose}>{texts.back}</Button>
    </Screen>
  );
}

/**
 * Draw the videos.
 * @return The screen.
 */
export function Videos({onClose}: Props): ReactElement {
  const {texts} = useLanguage();
  return (
    <VideoScreen first="about" backLabel={texts.goBack} onBack={onClose} />
  );
}
