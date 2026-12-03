/* Copyright 2020 The TensorFlow Authors. All Rights Reserved.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
==============================================================================*/
import {
  ChangeDetectionStrategy,
  Component,
  computed,
  Input,
  Signal,
} from '@angular/core';
import {toSignal} from '@angular/core/rxjs-interop';
import {Store} from '@ngrx/store';
import {map, skip, startWith} from 'rxjs/operators';
import {State} from '../../../app_state';
import {getEnableGlobalPins} from '../../../selectors';
import {DeepReadonly} from '../../../util/types';
import {metricsClearAllPinnedCards} from '../../actions';
import {
  getLastPinnedCardTime,
  getPinnedCardsWithMetadata,
  getUnresolvedImportedPinnedCards,
} from '../../store';
import {CardObserver} from '../card_renderer/card_lazy_loader';
import {CardIdWithMetadata} from '../metrics_view_types';

@Component({
  standalone: false,
  selector: 'metrics-pinned-view',
  template: `
    <metrics-pinned-view-component
      [cardIdsWithMetadata]="cardIdsWithMetadata()"
      [lastPinnedCardTime]="lastPinnedCardTime$ | async"
      [cardObserver]="cardObserver"
      [showClearAllPins]="showClearAllPins()"
      (onClearAllPinsClicked)="onClearAllPinsClicked()"
    ></metrics-pinned-view-component>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PinnedViewContainer {
  @Input() cardObserver!: CardObserver;

  constructor(private readonly store: Store<State>) {
    this.cardIdsWithMetadata = toSignal(
      this.store.select(getPinnedCardsWithMetadata).pipe(
        map((cards) => cards as DeepReadonly<CardIdWithMetadata>[]),
        startWith([] as DeepReadonly<CardIdWithMetadata>[])
      ),
      {requireSync: true}
    );
    // Genuinely async: skip(1) means no synchronous value on subscribe, so
    // this stays on AsyncPipe. See lastPinnedCardTime's nullable widening in
    // pinned_view_component.ts.
    this.lastPinnedCardTime$ = this.store.select(getLastPinnedCardTime).pipe(
      // Ignore the first value on component load, only reacting to new
      // pins after page load.
      skip(1)
    );
    const globalPinsEnabled = this.store.selectSignal(getEnableGlobalPins);
    const unresolvedPins = this.store.selectSignal(
      getUnresolvedImportedPinnedCards
    );
    this.showClearAllPins = computed(
      () =>
        globalPinsEnabled() &&
        (this.cardIdsWithMetadata().length > 0 || unresolvedPins().length > 0)
    );
  }

  readonly cardIdsWithMetadata: Signal<DeepReadonly<CardIdWithMetadata>[]>;

  readonly lastPinnedCardTime$;

  readonly showClearAllPins;

  onClearAllPinsClicked() {
    this.store.dispatch(metricsClearAllPinnedCards());
  }
}
