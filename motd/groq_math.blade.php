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
      if (!is_array($payload) || array_key_exists('prompt', $payload) || array_key_exists('expression', $payload)) {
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

  $expr = trim((string) data_get($payload, 'expression', '63 - 28 = ?'));
  $op = strtoupper((string) data_get($payload, 'operation', 'UNIT 3: ADD & SUBTRACT WITHIN 100'));
  $prompt = (string) data_get($payload, 'prompt', 'Break apart tens and ones to solve!');
  $ans = (string) data_get($payload, 'answer', '35');
  $updatedAt = (string) data_get($payload, 'updated_at', now('America/New_York')->format('F d, h:i A'));

  $hasExpr = $expr !== '';
  $len = mb_strlen($expr);
  if ($len <= 7) {
      $fontSize = '104px';
  } elseif ($len <= 11) {
      $fontSize = '78px';
  } elseif ($len <= 16) {
      $fontSize = '58px';
  } else {
      $fontSize = '44px';
  }

  $promptLen = mb_strlen($prompt);
  $storyFontSize = $promptLen <= 75 ? '32px' : ($promptLen <= 105 ? '27px' : '23px');
  $ansLen = mb_strlen($ans);
  $ansFontSize = $ansLen <= 22 ? '24px' : ($ansLen <= 32 ? '20px' : '17px');
  $ansArrowPx = $ansLen <= 22 ? 20 : ($ansLen <= 32 ? 17 : 14);

  // Render arrow glyphs as crisp 1-bit inline SVGs so e-ink headless browsers never show tofu boxes
  $renderMath = function (string $text, int $arrowPx = 16): string {
      $escaped = e($text);
      $rightArrowSvg = '<svg width="' . $arrowPx . '" height="' . $arrowPx . '" viewBox="0 0 24 24" fill="none" stroke="#000000" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" style="display:inline-block;vertical-align:-0.16em;margin:0 3px;"><path d="M4 12h16"/><path d="M14 6l6 6-6 6"/></svg>';
      return str_replace('→', $rightArrowSvg, $escaped);
  };
@endphp

<div class="view view--full" style="background-color: #ffffff; width: 800px; height: 480px; padding: 25px; box-sizing: border-box; color: #000000; font-family: 'DejaVu Sans', 'Noto Sans', sans-serif;">
  <div class="layout layout--col h--full w--full gap--none">

    <div class="flex flex--col pb--2 mb--2" style="border-bottom: 4px solid #000000; width: 100%;">
      <div class="flex items--baseline justify--between">
        <span class="text--bold" style="font-size: 26px; color: #000000; letter-spacing: 1px;">DAILY MATH</span>
        <span style="font-size: 11px; font-weight: 700; letter-spacing: 1px; text-transform: uppercase;">MCPS GRADE 2</span>
      </div>
      <div class="label--bold" style="font-size: 13px; letter-spacing: 1.3px; color: #000000; margin-top: 2px;">
        {{ $op }}
      </div>
    </div>

    <div class="flex flex--col items--center justify--center" style="height: 220px; max-height: 220px; padding: 10px 0; width: 100%;">
      @if($hasExpr)
        <div class="text--bold text--center" style="font-size: {{ $fontSize }}; line-height: 1; color: #000000; letter-spacing: 2px; white-space: nowrap;">
          {!! $renderMath($expr, 28) !!}
        </div>
        <div class="text--bold text--center mt--3" style="font-size: 17px; color: #000000; letter-spacing: 0.5px; line-height: 1.3; max-width: 720px;">
          {!! $renderMath($prompt, 15) !!}
        </div>
      @else
        <div class="text--bold text--center" style="font-size: {{ $storyFontSize }}; color: #000000; letter-spacing: 0.4px; line-height: 1.3; max-width: 720px;">
          {!! $renderMath($prompt, 22) !!}
        </div>
        <div style="margin-top: 16px; border: 2px solid #000000; padding: 4px 14px; font-size: 13px; font-weight: 800; letter-spacing: 1px; text-transform: uppercase;">
          WRITE AN EQUATION TO SOLVE!
        </div>
      @endif
    </div>

    <div class="pt--2" style="border-top: 3px solid #000000; height: 60px; margin-top: auto; width: 100%;">
      <div style="transform: rotate(180deg); text-align: center;">
        <span class="text--bold" style="letter-spacing: 1.5px; font-size: {{ $ansFontSize }}; color: #000000; display: block; line-height: 1.2;">
          {!! $renderMath($ans, $ansArrowPx) !!}
        </span>
      </div>
    </div>

    <div class="flex items--center justify--between mt--2 pt--1" style="border-top: 1px solid #000000; width: 100%; color: #000000; font-weight: 600;">
      <span style="font-size: 11px;">{{ $updatedAt }}</span>
      <span style="font-size: 11px; letter-spacing: 0.5px;">ANSWER UPSIDE DOWN<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#000000" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" style="display:inline-block;vertical-align:-0.15em;margin-left:4px;"><path d="M12 19V5"/><path d="M6 11l6-6 6 6"/></svg></span>
    </div>

  </div>
</div>
