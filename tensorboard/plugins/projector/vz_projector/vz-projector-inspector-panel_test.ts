/* Copyright 2026 The TensorFlow Authors. All Rights Reserved.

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
import {DataSet} from './data';
import {analyzeMetadata} from './data-provider';
import {ProjectorEventContext} from './projectorEventContext';
import './vz-projector-inspector-panel';

describe('Projector inspector panel', () => {
  let panel: HTMLElement;

  beforeEach(() => {
    panel = document.createElement('vz-projector-inspector-panel');
    document.body.appendChild(panel);
  });

  afterEach(() => {
    panel.remove();
  });

  it('keeps original sprites and local interactions when isolating points', () => {
    const points = Array.from({length: 9}, (_, index) => ({
      index,
      metadata: {label: `Sample ${index}`},
      vector: Float32Array.of(index, 1),
      projections: {},
    }));
    const original = new DataSet(points);
    const projector = {dataSet: original};
    const events = jasmine.createSpyObj<ProjectorEventContext>('events', [
      'registerSelectionChangedListener',
      'notifyHoverOverPoint',
      'notifySelectionChanged',
    ]);
    (panel as any).initialize(projector, events);
    const select =
      events.registerSelectionChangedListener.calls.mostRecent().args[0];
    select([], []);
    const spriteImage = new Image(3, 3);
    spriteImage.src = document.createElement('canvas').toDataURL();
    (panel as any).metadataChanged({
      stats: analyzeMetadata(
        ['label'],
        points.map((p) => p.metadata)
      ),
      spriteMetadata: {imagePath: 'sprite', singleImageDim: [1, 1]},
      spriteImage,
    });
    const root = panel.shadowRoot!;
    function showNeighbor(dataSet: DataSet, index: number) {
      projector.dataSet = dataSet;
      select([0], [{index, dist: 0.1}]);
      return root.querySelector<HTMLElement>('.sprite-image')!.style
        .backgroundPosition;
    }

    expect(showNeighbor(original, 8)).toBe('100% 100%');
    const subset = original.getSubset([4, 8, 2]);
    expect(showNeighbor(subset, 1)).toBe('100% 100%');
    const link = root.querySelector<HTMLElement>('.neighbor-link')!;
    expect(link.querySelector('.label')!.textContent).toBe('Sample 8');
    link.dispatchEvent(new MouseEvent('mouseenter'));
    expect(events.notifyHoverOverPoint).toHaveBeenCalledWith(1);
    link.click();
    expect(events.notifySelectionChanged).toHaveBeenCalledWith([1]);

    expect(showNeighbor(subset.getSubset([1, 0]), 1)).toBe('50% 50%');
    expect(showNeighbor(original, 1)).toBe('50% 0%');
  });
});
