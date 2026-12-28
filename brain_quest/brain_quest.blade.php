@php
  $payload = $data ?? [];
  for ($i = 0; $i < 5; $i++) {
      if (is_string($payload)) {
          $decoded = json_decode($payload, true);
          if (is_array($decoded)) {
              $payload = $decoded;
              continue;
          }
          break;
      }
      if (is_object($payload)) {
          $payload = json_decode(json_encode($payload), true) ?? [];
          continue;
      }
      if (!is_array($payload) || array_key_exists('question', $payload)) {
          break;
      }
      $unwrapped = false;
      foreach (['IDX_0', 'merge_variables', 'data', 'payload', 0] as $wrapper) {
          if (array_key_exists($wrapper, $payload)) {
              $inner = $payload[$wrapper];
              if (is_string($inner)) {
                  $inner = json_decode($inner, true);
              } elseif (is_object($inner)) {
                  $inner = json_decode(json_encode($inner), true);
              }
              if (is_array($inner)) {
                  $payload = $inner;
                  $unwrapped = true;
                  break;
              }
          }
      }
      if (!$unwrapped) {
          break;
      }
  }

  $gameMode  = data_get($payload, 'game_mode', "Wizard Merlin's Spell");
  $catTag    = strtoupper((string) data_get($payload, 'category_tag', 'MAGIC NUMBERS'));
  $banner    = strtoupper((string) data_get($payload, 'quest_banner', 'DAILY BRAIN QUEST'));
  $dayBadge  = data_get($payload, 'day_badge', 'School Day Quest');

  $question  = data_get($payload, 'question', 'Alex and Sam brew a potion: 14, 19, 24, 29, [ ? ]. What number finishes the spell?');
  $choiceA   = data_get($payload, 'choice_a', '31');
  $choiceB   = data_get($payload, 'choice_b', '34');
  $choiceC   = data_get($payload, 'choice_c', '35');
  $choiceD   = data_get($payload, 'choice_d', '39');

  $answer    = data_get($payload, 'answer', 'B) 34');
  $explain   = data_get($payload, 'explanation', 'Merlin adds 5 magic drops each step!');
  $updatedAt = data_get($payload, 'updated_at', now('America/New_York')->format('F d, h:i A'));

  $qLen = mb_strlen((string) $question);
  if ($qLen <= 40) {
      $qFontSize = '32px';
  } elseif ($qLen <= 75) {
      $qFontSize = '25px';
  } elseif ($qLen <= 105) {
      $qFontSize = '21px';
  } else {
      $qFontSize = '18px';
  }
@endphp

<div class="view view--full" style="background-color: #ffffff; width: 800px; height: 480px; padding: 22px 26px; box-sizing: border-box; color: #000000; font-family: 'DejaVu Sans', 'Noto Sans', sans-serif;">
  <div class="layout layout--col h--full w--full gap--none">

    <!-- Playful Quest Header -->
    <div class="flex flex--col pb--2 mb--2" style="border-bottom: 4px solid #000000; width: 100%;">
      <div class="flex items--center justify--between">
        <span class="text--bold" style="font-size: 24px; color: #000000; letter-spacing: 0.5px;">
          {{ $gameMode }}
        </span>
        <span style="background-color: #000000; color: #ffffff; font-size: 11px; font-weight: 800; padding: 3px 9px; letter-spacing: 0.8px;">
          {{ $catTag }}
        </span>
      </div>
      <div class="flex items--center justify--between" style="font-size: 12px; font-weight: 700; letter-spacing: 0.6px; color: #000000; margin-top: 4px;">
        <span><svg width="13" height="13" viewBox="0 0 24 24" fill="#000000" style="display:inline-block;vertical-align:-0.15em;margin-right:4px;"><polygon points="12 2 15 9 22 9.5 16.5 14 18.2 21 12 17.3 5.8 21 7.5 14 2 9.5 9 9"/></svg>{{ $banner }}</span>
        <span>{{ $dayBadge }}</span>
      </div>
    </div>

    <!-- Main Quest Story & Puzzle Stage -->
    <div class="flex flex--col items--center justify--center" style="height: 150px; max-height: 150px; padding: 6px 14px; width: 100%; text-align: center;">
      <div class="text--bold" style="font-size: {{ $qFontSize }}; line-height: 1.25; color: #000000; letter-spacing: 0.3px;">
        {{ $question }}
      </div>
    </div>

    <!-- 2x2 High-Contrast Choice Cards -->
    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; width: 100%; margin-bottom: 10px;">
      <div style="border: 2px solid #000000; padding: 8px 12px; font-size: 19px; font-weight: 700; color: #000000; display: flex; align-items: center;">
        <span style="background-color: #000000; color: #ffffff; font-weight: 900; font-size: 14px; padding: 2px 7px; margin-right: 10px;">A</span>
        <span>{{ $choiceA }}</span>
      </div>
      <div style="border: 2px solid #000000; padding: 8px 12px; font-size: 19px; font-weight: 700; color: #000000; display: flex; align-items: center;">
        <span style="background-color: #000000; color: #ffffff; font-weight: 900; font-size: 14px; padding: 2px 7px; margin-right: 10px;">B</span>
        <span>{{ $choiceB }}</span>
      </div>
      <div style="border: 2px solid #000000; padding: 8px 12px; font-size: 19px; font-weight: 700; color: #000000; display: flex; align-items: center;">
        <span style="background-color: #000000; color: #ffffff; font-weight: 900; font-size: 14px; padding: 2px 7px; margin-right: 10px;">C</span>
        <span>{{ $choiceC }}</span>
      </div>
      <div style="border: 2px solid #000000; padding: 8px 12px; font-size: 19px; font-weight: 700; color: #000000; display: flex; align-items: center;">
        <span style="background-color: #000000; color: #ffffff; font-weight: 900; font-size: 14px; padding: 2px 7px; margin-right: 10px;">D</span>
        <span>{{ $choiceD }}</span>
      </div>
    </div>

    <!-- Upside-Down Secret Decoder Strip -->
    <div class="pt--2" style="border-top: 3px solid #000000; height: 52px; margin-top: auto; width: 100%;">
      <div style="transform: rotate(180deg); text-align: center;">
        <span class="text--bold" style="letter-spacing: 0.6px; font-size: 17px; color: #000000; display: block; line-height: 1.15;">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#000000" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:inline-block;vertical-align:-0.18em;margin-right:5px;"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.8-1.2"/><circle cx="12" cy="16" r="1.5" fill="#000000"/></svg>{{ $answer }} — {{ $explain }}
        </span>
      </div>
    </div>

    <!-- Footer -->
    <div class="flex items--center justify--between mt--1 pt--1" style="border-top: 1px solid #000000; width: 100%; color: #000000; font-weight: 700;">
      <span style="font-size: 11px;">FLIP UPSIDE DOWN TO UNLOCK THE SECRET ANSWER!</span>
      <span style="font-size: 11px;">{{ $updatedAt }}</span>
    </div>

  </div>
</div>