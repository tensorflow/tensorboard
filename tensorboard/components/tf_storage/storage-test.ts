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

import {setFakeHash} from '../tf_globals/globals';
import {getObject, getObjectObserver, getString, setObject} from './storage';

describe('object storage', () => {
  afterEach(() => {
    setFakeHash('');
  });

  it('keeps a deselected Unicode run readable by the existing decoder', () => {
    const runSelectionState = {baseline: true, '实验-1': false};
    const storeSelection = getObjectObserver('runSelectionState', {});
    storeSelection.call({runSelectionState});

    expect(JSON.parse(atob(getString('runSelectionState')))).toEqual(
      runSelectionState
    );
  });

  it('round-trips Unicode values through the URL hash', () => {
    const state = {label: 'Ā🚀'};
    setObject('state', state);

    expect(getObject('state')).toEqual(state);
  });

  it('preserves the existing encoding for Latin-1 objects', () => {
    const state = {'café-1': 'baseline'};
    setObject('state', state);

    expect(getString('state')).toBe(btoa(JSON.stringify(state)));
  });
});
