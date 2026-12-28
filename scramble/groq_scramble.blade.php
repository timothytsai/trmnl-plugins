@php
  $word = strtoupper(trim((string) data_get($data, 'word', '')));
  $wordLen = mb_strlen($word);
  $scrambled = data_get($data, 'scrambled', '');
  $pos = data_get($data, 'part_of_speech', '');
  $definition = data_get($data, 'definition', '');
  $example = data_get($data, 'example', '');
  $unit = data_get($data, 'unit', 'MCPS Grade 2 Word Scramble');
  $difficulty = data_get($data, 'difficulty', '');
  $isAdvanced = (bool) data_get($data, 'is_advanced', false);
  $dateStr = now()->format('F d');

  if ($wordLen <= 5) {
      $tileClass = 'scramble-tile-sm';
  } elseif ($wordLen <= 7) {
      $tileClass = 'scramble-tile-md';
  } else {
      $tileClass = 'scramble-tile-lg';
  }
@endphp

<style>
  .scramble-tile-sm { font-size: 64px; letter-spacing: 18px; }
  .scramble-tile-md { font-size: 56px; letter-spacing: 12px; }
  .scramble-tile-lg { font-size: 44px; letter-spacing: 6px; }
  .badge-adv { background-color: #000000; color: #ffffff; }
  .badge-std { background-color: #f0f0f0; color: #000000; }
</style>

<div class="view view--full" style="background-color: #ffffff; width: 800px; height: 480px; padding: 25px; box-sizing: border-box; color: #000000; font-family: sans-serif; position: relative;">
  <div class="layout layout--col h--full w--full gap--none">

    <div class="flex items--center justify--between pb--2 mb--2" style="border-bottom: 4px solid #000000; width: 100%;">
      <span class="text--bold" style="font-size: 26px; color: #000000; letter-spacing: 1px;">UNSCRAMBLE THE WORD!</span>
      @if ($difficulty !== '')
        <span class="text--bold {{ $isAdvanced ? 'badge-adv' : 'badge-std' }}" style="font-size: 12px; padding: 3px 8px; border: 2px solid #000000;">
          {{ $difficulty }}
        </span>
      @endif
    </div>

    @if ($wordLen > 0)
      <div class="flex flex--col items--center justify--center" style="min-height: 205px; width: 100%; margin: 5px auto;">
        <div class="text--bold {{ $tileClass }}" style="border: 4px solid #000000; padding: 10px 10px; width: 660px; text-align: center; box-sizing: border-box; background-color: #f0f0f0; white-space: nowrap; overflow: hidden; text-overflow: clip;">
          {{ $scrambled }}
        </div>

        <div class="text--bold mt--2" style="font-size: 15px; color: #000000; letter-spacing: 0.5px; text-align: center; max-width: 720px; line-height: 1.4;">
          Can you guess the {{ $wordLen }}-letter word{{ $pos !== '' ? ' (' . $pos . ')' : '' }}?

          @if ($definition !== '')
            <div style="font-weight: normal; font-size: 14px; color: #111111; margin-top: 6px; padding: 0 15px;">
              <strong>Definition:</strong> {{ $definition }}
            </div>
          @endif

          @if ($example !== '')
            <div style="font-weight: normal; font-style: italic; font-size: 13px; color: #333333; margin-top: 4px; padding: 0 15px;">
              <strong>Clue:</strong> "{{ $example }}"
            </div>
          @endif
        </div>
      </div>

      <div style="width: 750px; margin: 5px auto 0 auto; text-align: center; height: 20px; line-height: 20px; clear: both;">
        <div style="float: left; width: 250px; height: 2px; background-color: #000000; margin-top: 9px;"></div>
        <div class="label--bold" style="float: left; width: 250px; font-size: 12px; color: #000000; letter-spacing: 1px; text-transform: uppercase;">
          ANSWER BELOW
        </div>
        <div style="float: right; width: 250px; height: 2px; background-color: #000000; margin-top: 9px;"></div>
      </div>

      <div style="width: 750px; height: 40px; margin: 10px auto 0 auto; position: relative; text-align: center; clear: both;">
        <div style="transform: rotate(180deg); width: 100%; text-align: center;">
          <span class="text--bold" style="letter-spacing: 4px; color: #000000; font-size: 24px; display: block; text-align: center; text-indent: 4px; white-space: nowrap;">
            {{ $word }}
          </span>
        </div>
      </div>
    @else
      <div class="flex flex--col items--center justify--center" style="height: 270px; width: 100%;">
        <div class="text--bold" style="font-size: 32px; border: 4px dashed #000000; padding: 30px; width: 640px; text-align: center; box-sizing: border-box; background-color: #f0f0f0;">
          WAITING FOR WORD...
        </div>
        <div class="mt--3" style="font-size: 14px; color: #666666;">
          Run generate_groq_scramble.py or check local storage JSON path.
        </div>
      </div>
    @endif

    <div class="flex items--center justify--between mt--auto pt--1" style="border-top: 2px solid #000000; color: #000000; font-weight: 600; width: 100%;">
      <span style="font-size: 11px;">{{ $unit }}</span>
      <span style="font-size: 11px;">{{ $dateStr }}</span>
    </div>

  </div>
</div>