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
      if (!is_array($payload) || array_key_exists('prompt', $payload) || array_key_exists('visual_lines', $payload)) {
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

  // 1-bit monochrome inline SVG icons (zero dependency on container emoji fonts)
  $svgIcons = [
      'star'       => '<polygon points="12 2 15 9 22 9.5 16.5 14 18.2 21 12 17.3 5.8 21 7.5 14 2 9.5 9 9" fill="#000000"/>',
      'heart'      => '<path d="M12 21s-7.5-4.8-9.3-9C1.3 8.5 3.6 5 7 5c2 0 3.7 1.1 5 2.8C13.3 6.1 15 5 17 5c3.4 0 5.7 3.5 4.3 7-1.8 4.2-9.3 9-9.3 9z" fill="#000000"/>',
      'sun'        => '<circle cx="12" cy="12" r="4.5" fill="#000000"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M19.1 4.9l-1.8 1.8M6.7 17.3l-1.8 1.8"/>',
      'moon'       => '<path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z" fill="#000000"/>',
      'umbrella'   => '<path d="M3 12a9 9 0 0 1 18 0H3z" fill="#000000"/><path d="M12 12v7a2 2 0 0 1-4 0"/>',
      'search'     => '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21" stroke-width="2.5"/>',
      'eye'        => '<path d="M2 12s3.8-6 10-6 10 6 10 6-3.8 6-10 6-10-6-10-6z"/><circle cx="12" cy="12" r="3" fill="#000000"/>',
      'music'      => '<path d="M9 18V6l11-2v12"/><circle cx="6.5" cy="18" r="2.5" fill="#000000"/><circle cx="17.5" cy="16" r="2.5" fill="#000000"/>',
      'paw'        => '<ellipse cx="12" cy="16" rx="4.5" ry="3.5" fill="#000000"/><circle cx="6.5" cy="10.5" r="2" fill="#000000"/><circle cx="10" cy="7.5" r="2" fill="#000000"/><circle cx="14" cy="7.5" r="2" fill="#000000"/><circle cx="17.5" cy="10.5" r="2" fill="#000000"/>',
      'handshake'  => '<path d="M3 11l4-4 4 3 4-3 6 4-3 4-4-2-3 3-4-2-4-3z"/><path d="M7 15l3 3 5-3"/>',
      'unlock'     => '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.8-1.2"/><circle cx="12" cy="16" r="1.5" fill="#000000"/>',
      'car'        => '<path d="M3 14l2-5h14l2 5v4H3v-4z"/><circle cx="7" cy="18" r="2" fill="#000000"/><circle cx="17" cy="18" r="2" fill="#000000"/><path d="M6 12h12"/>',
      'bus'        => '<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M3 11h18M8 5v6M16 5v6"/><circle cx="7" cy="18.5" r="1.8" fill="#000000"/><circle cx="17" cy="18.5" r="1.8" fill="#000000"/>',
      'train'      => '<rect x="5" y="4" width="14" height="13" rx="2"/><path d="M5 11h14M9 4v7M15 4v7M7 20l2-3M17 20l-2-3"/><circle cx="8.5" cy="14" r="1" fill="#000000"/><circle cx="15.5" cy="14" r="1" fill="#000000"/>',
      'rocket'     => '<path d="M12 2c3.5 3 5 7 5 11l-5 3-5-3c0-4 1.5-8 5-11z"/><circle cx="12" cy="9.5" r="1.8" fill="#000000"/><path d="M7 13l-3 3h4M17 13l3 3h-4M10 18l2 4 2-4"/>',
      'boat'       => '<path d="M12 3v12M12 4l7 9h-7M12 6l-6 7h6"/><path d="M3 16h18l-2.5 4h-13L3 16z" fill="#000000"/>',
      'plane'      => '<path d="M2 12l20-6-6 8 4 6-6-3-4 4v-5l-8-4z" fill="#000000"/>',
      'truck'      => '<rect x="2" y="7" width="12" height="10"/><path d="M14 10h5l3 3v4h-8v-7z"/><circle cx="6.5" cy="18" r="2" fill="#000000"/><circle cx="18" cy="18" r="2" fill="#000000"/>',
      'fire_truck' => '<rect x="2" y="8" width="13" height="9"/><path d="M15 10h4l3 3v4h-7v-7zM4 5h10M6 5v3M10 5v3"/><circle cx="6.5" cy="18" r="2" fill="#000000"/><circle cx="18" cy="18" r="2" fill="#000000"/>',
      'tractor'    => '<path d="M4 11h6V6h5l1 5h4v5h-3"/><circle cx="7.5" cy="16.5" r="4"/><circle cx="7.5" cy="16.5" r="1.5" fill="#000000"/><circle cx="18.5" cy="18" r="2.2" fill="#000000"/>',
      'helicopter' => '<path d="M3 5h18M12 5v4"/><rect x="8" y="9" width="11" height="7" rx="3"/><path d="M8 12H3l-1-2M7 19h12M10 16v3M16 16v3"/>',
      'house'      => '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><rect x="10" y="14" width="4" height="6" fill="#000000"/>',
      'tree'       => '<path d="M12 3l6 7h-3l4 6H5l4-6H6l6-7z" fill="#000000"/><rect x="10.5" y="16" width="3" height="5" fill="#000000"/>',
      'flower'     => '<circle cx="12" cy="12" r="2.5" fill="#000000"/><circle cx="12" cy="6.5" r="2.5"/><circle cx="12" cy="17.5" r="2.5"/><circle cx="6.5" cy="12" r="2.5"/><circle cx="17.5" cy="12" r="2.5"/>',
      'apple'      => '<path d="M12 7c-3-2-7 0-7 5 0 4.5 3 9 7 8 4 1 7-3.5 7-8 0-5-4-7-7-5z" fill="#000000"/><path d="M12 6c0-2 1.5-3.5 3.5-3.5"/>',
      'banana'     => '<path d="M5 17c4 2 11 0 14-8 .5-1.5 1-3 .5-4-1 4-5 9-12 9-1.5 0-3 .5-2.5 3z" fill="#000000"/>',
      'grape'      => '<path d="M12 3v3"/><circle cx="10" cy="9" r="2.2" fill="#000000"/><circle cx="14" cy="9" r="2.2" fill="#000000"/><circle cx="8" cy="13" r="2.2" fill="#000000"/><circle cx="12" cy="13" r="2.2" fill="#000000"/><circle cx="16" cy="13" r="2.2" fill="#000000"/><circle cx="10" cy="17" r="2.2" fill="#000000"/><circle cx="14" cy="17" r="2.2" fill="#000000"/><circle cx="12" cy="20.5" r="2" fill="#000000"/>',
      'pizza'      => '<path d="M12 3L3 20c5.5 2 12.5 2 18 0L12 3z"/><circle cx="12" cy="12" r="1.4" fill="#000000"/><circle cx="9" cy="16" r="1.4" fill="#000000"/><circle cx="15" cy="16" r="1.4" fill="#000000"/>',
      'cookie'     => '<circle cx="12" cy="12" r="9"/><circle cx="9" cy="9" r="1.3" fill="#000000"/><circle cx="15" cy="10" r="1.3" fill="#000000"/><circle cx="10" cy="15" r="1.3" fill="#000000"/><circle cx="15" cy="15" r="1.3" fill="#000000"/>',
      'cake'       => '<rect x="4" y="11" width="16" height="9" rx="1"/><path d="M4 15h16M8 11V7M12 11V7M16 11V7"/><circle cx="8" cy="5" r="1" fill="#000000"/><circle cx="12" cy="5" r="1" fill="#000000"/><circle cx="16" cy="5" r="1" fill="#000000"/>',
      'hat'        => '<rect x="6" y="4" width="12" height="12" rx="1" fill="#000000"/><path d="M2 17h20" stroke-width="2.5"/>',
      'balloon'    => '<ellipse cx="12" cy="9.5" rx="6" ry="7.5" fill="#000000"/><path d="M12 17c-1 2 1 3 0 5"/>',
      'shirt'      => '<path d="M8 4l4 2 4-2 5 4-3 3-2-1v10H8V10l-2 1-3-3 5-4z"/>',
      'shoe'       => '<path d="M4 16V9l4 1 3 3h6a3 3 0 0 1 3 3v2H4v-2z" fill="#000000"/>',
      'spoon'      => '<ellipse cx="12" cy="7" rx="3.5" ry="4.5" fill="#000000"/><path d="M12 11.5V21" stroke-width="2.5"/>',
      'fork'       => '<path d="M8 3v6a4 4 0 0 0 8 0V3M12 3v18" stroke-width="2"/>',
      'fish'       => '<path d="M16 12c0 3.5-3.5 6-7.5 6-2 0-4.5-1.5-6-6 1.5-4.5 4-6 6-6 4 0 7.5 2.5 7.5 6z" fill="#000000"/><polygon points="16 12 22 7 22 17" fill="#000000"/><circle cx="7" cy="11" r="1.2" fill="#ffffff" stroke="none"/>',
      'frog'       => '<circle cx="8" cy="7" r="2.8"/><circle cx="16" cy="7" r="2.8"/><circle cx="8" cy="7" r="1.1" fill="#000000"/><circle cx="16" cy="7" r="1.1" fill="#000000"/><ellipse cx="12" cy="14.5" rx="8" ry="5.5"/><path d="M8 15.5c1.5 1.5 6.5 1.5 8 0"/>',
      'cat'        => '<path d="M5 10V4l4 3h6l4-3v6a7 7 0 0 1-14 0z"/><circle cx="9.5" cy="11.5" r="1.2" fill="#000000"/><circle cx="14.5" cy="11.5" r="1.2" fill="#000000"/><path d="M11 14h2l-1 1zM3 13h3M18 13h3"/>',
      'dog'        => '<path d="M6 9c-2 0-3 2-3 5s1 3 3 2M18 9c2 0 3 2 3 5s-1 3-3 2"/><rect x="6" y="6" width="12" height="13" rx="5"/><circle cx="9.5" cy="11" r="1.2" fill="#000000"/><circle cx="14.5" cy="11" r="1.2" fill="#000000"/><ellipse cx="12" cy="14.5" rx="2" ry="1.3" fill="#000000"/>',
      'bird'       => '<path d="M4 16c1-6 5-10 10-10a4 4 0 0 1 4 4l3 1-3 2c0 4-3 7-8 7H4v-4z" fill="#000000"/><circle cx="14.5" cy="9.5" r="1.1" fill="#ffffff" stroke="none"/>',
      'duck'       => '<circle cx="15" cy="7.5" r="3" fill="#000000"/><path d="M18 7.5l3 1-3 1"/><path d="M4 13c0 4 3 6 8 6s7-2 7-6c-2 0-3-2-5-2-3 0-4 2-10 2z" fill="#000000"/>',
      'owl'        => '<path d="M6 5l2 2h8l2-2v12a6 6 0 0 1-12 0V5z"/><circle cx="9.5" cy="10.5" r="2.2"/><circle cx="14.5" cy="10.5" r="2.2"/><circle cx="9.5" cy="10.5" r="0.9" fill="#000000"/><circle cx="14.5" cy="10.5" r="0.9" fill="#000000"/><polygon points="12 12.5 10.5 14.5 13.5 14.5" fill="#000000"/>',
      'bee'        => '<ellipse cx="12" cy="13.5" rx="7" ry="4.5"/><path d="M9 9.5v8M12 9v9M15 9.5v8"/><ellipse cx="9.5" cy="6.5" rx="2.5" ry="2"/><ellipse cx="14.5" cy="6.5" rx="2.5" ry="2"/>',
      'butterfly'  => '<path d="M12 6v12"/><path d="M12 11C9 6 3 5 3 10c0 3 4 4 9 3M12 11c3-5 9-6 9-1 0 3-4 4-9 3M12 14c-3 0-7 2-6 5 1 2 4 1 6-2M12 14c3 0 7 2 6 5-1 2-4 1-6-2" fill="#000000"/>',
      'ladybug'    => '<circle cx="12" cy="13.5" r="7"/><path d="M12 6.5v14M9 5.5a3 3 0 0 1 6 0" fill="#000000"/><circle cx="9" cy="12" r="1.2" fill="#000000"/><circle cx="15" cy="12" r="1.2" fill="#000000"/><circle cx="9" cy="16" r="1.2" fill="#000000"/><circle cx="15" cy="16" r="1.2" fill="#000000"/>',
      'turtle'     => '<path d="M5 14a7 6 0 0 1 14 0H5z" fill="#000000"/><circle cx="20" cy="12" r="2" fill="#000000"/><path d="M7 14v4M16 14v4M4 14l-2 1"/>',
      'whale'      => '<path d="M3 14c0-4 4-7 10-7 5 0 8 3 8 7 0 3-3 5-8 5H7c-2.5 0-4-2-4-5z" fill="#000000"/><path d="M13 7V4m0 0l-2-1m2 1l2-1"/><circle cx="7.5" cy="13" r="1.2" fill="#ffffff" stroke="none"/>',
      'crab'       => '<ellipse cx="12" cy="14" rx="6" ry="4" fill="#000000"/><path d="M6 12L3 7l3 1M18 12l3-5-3 1M6 16l-3 2M18 16l3 2M7 18l-2 2M17 18l2 2"/>',
      'octopus'    => '<circle cx="12" cy="9" r="5.5" fill="#000000"/><circle cx="10" cy="9" r="1" fill="#ffffff" stroke="none"/><circle cx="14" cy="9" r="1" fill="#ffffff" stroke="none"/><path d="M7 14c-1 3-2 5-3 6M10 14.5c0 3-1 5-1 6.5M14 14.5c0 3 1 5 1 6.5M17 14c1 3 2 5 3 6"/>',
      'penguin'    => '<ellipse cx="12" cy="13" rx="6" ry="8" fill="#000000"/><ellipse cx="12" cy="15" rx="3.5" ry="5" fill="#ffffff" stroke="none"/><circle cx="10" cy="9" r="0.9" fill="#ffffff" stroke="none"/><circle cx="14" cy="9" r="0.9" fill="#ffffff" stroke="none"/><polygon points="12 10 10.5 11.5 13.5 11.5" fill="#ffffff" stroke="none"/>',
      'bunny'      => '<ellipse cx="9" cy="7" rx="2" ry="5"/><ellipse cx="15" cy="7" rx="2" ry="5"/><circle cx="12" cy="15.5" r="5.5"/><circle cx="10" cy="14.5" r="1" fill="#000000"/><circle cx="14" cy="14.5" r="1" fill="#000000"/>',
      'bear'       => '<circle cx="6.5" cy="7" r="2.5" fill="#000000"/><circle cx="17.5" cy="7" r="2.5" fill="#000000"/><circle cx="12" cy="13" r="6.5"/><circle cx="9.8" cy="11.5" r="1.1" fill="#000000"/><circle cx="14.2" cy="11.5" r="1.1" fill="#000000"/><ellipse cx="12" cy="14.5" rx="2.2" ry="1.5" fill="#000000"/>',
      'elephant'   => '<path d="M6 10a6 5 0 0 1 12 0v5h-3v4h-3v-4H9v4H6v-9z" fill="#000000"/><path d="M18 11c2 0 3 2 3 5 0 1.5-1 2.5-2 2.5"/>',
      'giraffe'    => '<path d="M13 4h4v4h-2v6h3v6h-2v-4h-6v4H8v-6h5V4z" fill="#000000"/><path d="M14 4V2M16 4V2"/>',
      'lion'       => '<circle cx="12" cy="12" r="8.5" stroke-dasharray="2.5 1.5"/><circle cx="12" cy="12" r="5.2"/><circle cx="10" cy="11" r="1" fill="#000000"/><circle cx="14" cy="11" r="1" fill="#000000"/><polygon points="12 12.5 10.8 14 13.2 14" fill="#000000"/>',
      'zebra'      => '<rect x="5" y="9" width="13" height="7" rx="2"/><path d="M15 9l3-5h3v4l-3 2M7 16v4M16 16v4M8 9v7M11 9v7M14 9v7"/>',
      'pig'        => '<circle cx="12" cy="13" r="7"/><path d="M6 8L4 4l4 2M18 8l2-4-4 2"/><ellipse cx="12" cy="14.5" rx="3" ry="2"/><circle cx="11" cy="14.5" r="0.7" fill="#000000"/><circle cx="13" cy="14.5" r="0.7" fill="#000000"/><circle cx="9.5" cy="10.5" r="1" fill="#000000"/><circle cx="14.5" cy="10.5" r="1" fill="#000000"/>',
      'fox'        => '<polygon points="4 5 10 9 14 9 20 5 19 14 12 20 5 14"/><circle cx="9.5" cy="12.5" r="1.1" fill="#000000"/><circle cx="14.5" cy="12.5" r="1.1" fill="#000000"/><circle cx="12" cy="17.5" r="1.3" fill="#000000"/>',
      'hen'        => '<path d="M5 14c0-4 3-7 7-7 2 0 4 1 5 3l3 1-3 2c0 4-3 6-7 6-3 0-5-2-5-5z" fill="#000000"/><path d="M12 7V4m-2 3l-1-2m5 2l1-2"/>',
      'mouse'      => '<circle cx="7" cy="8" r="3.2"/><circle cx="17" cy="8" r="3.2"/><circle cx="12" cy="14" r="5.5"/><circle cx="10" cy="13" r="1" fill="#000000"/><circle cx="14" cy="13" r="1" fill="#000000"/><circle cx="12" cy="16" r="1.2" fill="#000000"/>',
      'snake'      => '<path d="M5 18c0-3 4-3 7-3s7 0 7-3-4-3-7-3-6 0-6-3c0-2 2-3 5-3h4" stroke-width="2.6"/><circle cx="15" cy="5.5" r="1" fill="#000000"/>',
      'goat'       => '<path d="M7 7L5 3M17 7l2-4"/><path d="M6 9h12l-2 10H8L6 9z"/><circle cx="9.5" cy="12" r="1" fill="#000000"/><circle cx="14.5" cy="12" r="1" fill="#000000"/><path d="M10 19l2 2 2-2"/>',
  ];

  $renderText = function ($text, $px = 24) use ($svgIcons) {
      $escaped = e((string) $text);
      return preg_replace_callback('/:([a-z_]+):/', function ($m) use ($svgIcons, $px) {
          $key = $m[1];
          if (!isset($svgIcons[$key])) {
              return $m[0];
          }
          $size = (int) $px;
          return '<svg width="' . $size . '" height="' . $size . '" viewBox="0 0 24 24" fill="none" stroke="#000000" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" style="display:inline-block;vertical-align:-0.18em;flex-shrink:0;">' . $svgIcons[$key] . '</svg>';
      }, $escaped);
  };

  $visualLen = function ($str) {
      return mb_strlen(preg_replace('/:([a-z_]+):/', 'X', (string) $str));
  };

  $gameMode   = data_get($payload, 'game_mode', ':train: Pattern Train');
  $banner     = strtoupper((string) data_get($payload, 'quest_banner', 'DAILY BRAIN SPARK'));
  $dayBadge   = data_get($payload, 'day_badge', 'Happy Explorer Day!');

  $visualType  = (string) data_get($payload, 'visual_type', 'big_line');
  $visualLines = data_get($payload, 'visual_lines', ['●   ▲   ●   ▲   ●   [ ? ]']);
  if (is_string($visualLines)) {
      $visualLines = [$visualLines];
  } elseif (!is_array($visualLines)) {
      $visualLines = [];
  }

  $prompt    = data_get($payload, 'prompt', 'Choo-choo! What comes next on the Pattern Train?');
  $choiceA   = data_get($payload, 'choice_a', '▲');
  $choiceB   = data_get($payload, 'choice_b', '●');
  $choiceC   = data_get($payload, 'choice_c', '★');

  $hostTip   = data_get($payload, 'host_tip', 'Co-Op Tip: Say the pattern out loud like a song together!');
  $answer    = data_get($payload, 'answer', 'A) ▲');
  $explain   = data_get($payload, 'explanation', '▲ is next because circle, triangle repeats!');
  $updatedAt = data_get($payload, 'updated_at', now('America/New_York')->format('F d, h:i A'));

  $firstLineLen = $visualLen($visualLines[0] ?? '');
  if ($visualType === 'big_line') {
      if ($firstLineLen <= 14) {
          $bigFontSize = 52;
      } elseif ($firstLineLen <= 19) {
          $bigFontSize = 40;
      } elseif ($firstLineLen <= 25) {
          $bigFontSize = 33;
      } else {
          $bigFontSize = 28;
      }
  } else {
      $bigFontSize = 34;
  }

  $gridFontSize = count($visualLines) <= 2 ? 40 : 31;

  $maxChoiceLen = max(
      $visualLen($choiceA),
      $visualLen($choiceB),
      $visualLen($choiceC)
  );
  $choiceFontSize = $maxChoiceLen <= 3 ? 36 : ($maxChoiceLen <= 10 ? 24 : 19);
@endphp

<div class="view view--full" style="background-color: #ffffff; width: 800px; height: 480px; padding: 18px 24px; box-sizing: border-box; color: #000000; font-family: 'DejaVu Sans', 'Noto Sans', sans-serif;">
  <div class="layout layout--col h--full w--full gap--none">

    <!-- Playful Header -->
    <div class="flex flex--col pb--2 mb--1" style="border-bottom: 4px solid #000000; width: 100%;">
      <div class="flex items--center justify--between">
        <span class="text--bold" style="font-size: 25px; color: #000000; letter-spacing: 0.4px;">
          {!! $renderText($gameMode, 26) !!}
        </span>
      </div>
      <div class="flex items--center justify--between" style="font-size: 12px; font-weight: 700; letter-spacing: 0.6px; color: #000000; margin-top: 3px;">
        <span>{!! $renderText(':star: ' . $banner, 13) !!}</span>
        <span>{{ $dayBadge }}</span>
      </div>
    </div>

    <!-- Visual Centerpiece Stage -->
    <div class="flex flex--col items--center justify--center" style="height: 182px; max-height: 182px; width: 100%; padding: 4px 8px; box-sizing: border-box;">
      @if ($visualType === 'grid')
        <div style="border: 3px solid #000000; padding: 8px 24px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;">
          @foreach ($visualLines as $line)
            <div class="text--bold" style="font-size: {{ $gridFontSize }}px; line-height: 1.12; letter-spacing: 4px; white-space: pre;">{!! $renderText($line, $gridFontSize) !!}</div>
          @endforeach
        </div>
      @elseif ($visualType === 'clues')
        <div style="border: 3px solid #000000; padding: 8px 16px; width: 100%; box-sizing: border-box; text-align: left;">
          @foreach ($visualLines as $line)
            <div class="text--bold" style="font-size: 19px; line-height: 1.32; color: #000000;">{!! $renderText($line, 20) !!}</div>
          @endforeach
        </div>
      @else
        <div class="text--bold" style="font-size: {{ $bigFontSize }}px; line-height: 1.15; letter-spacing: 1px; text-align: center; white-space: nowrap;">{!! $renderText($visualLines[0] ?? '', $bigFontSize) !!}</div>
      @endif

      <div class="text--bold" style="font-size: 18px; line-height: 1.2; text-align: center; margin-top: 8px; color: #000000;">
        {!! $renderText($prompt, 20) !!}
      </div>
    </div>

    <!-- 3 Giant Pointable Choice Cards (A / B / C) -->
    <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; width: 100%; margin-top: 2px; margin-bottom: 8px;">
      <div style="border: 3px solid #000000; padding: 8px 10px; min-height: 56px; display: flex; align-items: center; justify-content: center; gap: 10px; box-sizing: border-box;">
        <span style="background-color: #000000; color: #ffffff; font-weight: 900; font-size: 15px; padding: 3px 8px;">A</span>
        <span class="text--bold" style="font-size: {{ $choiceFontSize }}px; line-height: 1.1; color: #000000;">{!! $renderText($choiceA, $choiceFontSize) !!}</span>
      </div>
      <div style="border: 3px solid #000000; padding: 8px 10px; min-height: 56px; display: flex; align-items: center; justify-content: center; gap: 10px; box-sizing: border-box;">
        <span style="background-color: #000000; color: #ffffff; font-weight: 900; font-size: 15px; padding: 3px 8px;">B</span>
        <span class="text--bold" style="font-size: {{ $choiceFontSize }}px; line-height: 1.1; color: #000000;">{!! $renderText($choiceB, $choiceFontSize) !!}</span>
      </div>
      <div style="border: 3px solid #000000; padding: 8px 10px; min-height: 56px; display: flex; align-items: center; justify-content: center; gap: 10px; box-sizing: border-box;">
        <span style="background-color: #000000; color: #ffffff; font-weight: 900; font-size: 15px; padding: 3px 8px;">C</span>
        <span class="text--bold" style="font-size: {{ $choiceFontSize }}px; line-height: 1.1; color: #000000;">{!! $renderText($choiceC, $choiceFontSize) !!}</span>
      </div>
    </div>

    <!-- 2nd Grader Co-Op / Host Strip -->
    <div style="border: 2px solid #000000; padding: 5px 10px; width: 100%; box-sizing: border-box; text-align: center; font-size: 14px; font-weight: 700; line-height: 1.2; color: #000000; margin-bottom: 6px;">
      {!! $renderText(':handshake: ' . $hostTip, 16) !!}
    </div>

    <!-- Upside-Down Secret Answer Strip -->
    <div class="pt--1" style="border-top: 3px solid #000000; height: 40px; margin-top: auto; width: 100%; display: flex; align-items: center; justify-content: center;">
      <div style="transform: rotate(180deg); text-align: center; width: 100%;">
        <span class="text--bold" style="letter-spacing: 0.5px; font-size: 15px; color: #000000; display: block; line-height: 1.15;">
          {!! $renderText(':unlock: ' . $answer . ' — ' . $explain, 16) !!}
        </span>
      </div>
    </div>

    <!-- Footer -->
    <div class="flex items--center justify--between mt--1 pt--1" style="border-top: 1px solid #000000; width: 100%; color: #000000; font-weight: 700;">
      <span style="font-size: 11px;">FLIP UPSIDE DOWN TO CHECK THE ANSWER!</span>
      <span style="font-size: 11px;">{{ $updatedAt }}</span>
    </div>

  </div>
</div>
