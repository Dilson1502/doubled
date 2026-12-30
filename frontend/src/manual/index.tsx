/**
 * @file Keep the place of the manual and the videos, which are another piece of
 * work. Replace these two components and leave their properties as they are.
 */

import type {ReactElement} from 'react';

import {Button} from '../components/button.tsx';
import {Logo} from '../components/logo.tsx';
import {Screen} from '../components/screen.tsx';
import {useLanguage} from '../i18n/index.ts';

interface Props {
  readonly onClose: () => void;
}

/**
 * Draw a page without content yet.
 * @return The screen.
 */
function ComingSoon({
  title,
  onClose,
}: Props & {readonly title: string}): ReactElement {
  const {texts} = useLanguage();
  return (
    <Screen
      left={
        <div className="small-logo">
          <Logo />
        </div>
      }
    >
      <h1 className="title title-20">{title}</h1>
      <p className="big">{texts.comingSoon}</p>
      <Button onPress={onClose}>{texts.back}</Button>
    </Screen>
  );
}

/**
 * Draw the manual.
 * @return The screen.
 */
export function Manual({onClose}: Props): ReactElement {
  const {texts} = useLanguage();
  return <ComingSoon title={texts.manual} onClose={onClose} />;
}

/**
 * Draw the videos.
 * @return The screen.
 */
export function Videos({onClose}: Props): ReactElement {
  const {texts} = useLanguage();
  return <ComingSoon title={texts.videos} onClose={onClose} />;
}
