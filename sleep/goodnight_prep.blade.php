@props(['size' => 'full'])
@php
    /*
     * LARAPAPER CONFIGURATION (Sleep Mode Plugin: Tomorrow Prep / Goodnight)
     * Plugin Settings:
     *   - Data Strategy: polling
     *   - Polling Verb: GET
     *   - Polling URL (multi-line, either order works):
     *       https://script.google.com/macros/s/YOUR_ACTUAL_SCRIPT_ID/exec
     *       https://api.met.no/weatherapi/locationforecast/2.0/compact?lat=YOUR_LAT&lon=YOUR_LON
     * Device Settings:
     *   - Sleep Mode: Enabled (e.g. 21:30 to 06:30)
     *   - Sleep Screen Plugin: Select this plugin
     */

    $wakeLabel = '6:30 AM';
    $tz = 'America/New_York';
    $now = \Carbon\Carbon::now($tz);

    // If rendered in the evening (>= 3 PM), preview tomorrow; if rendered after midnight, preview today.
    $targetDay = $now->hour >= 15 ? $now->copy()->addDay()->startOfDay() : $now->copy()->startOfDay();
    $targetEnd = $targetDay->copy()->endOfDay();
    $targetDateStr = $targetDay->format('Y-m-d');
    $targetHeader = strtoupper($targetDay->format('l, M j'));

    // Unwrap LaraPaper payload (handles IDX_0 / IDX_1 multi-poll or single payload)
    $raw = $data ?? [];
    if (is_string($raw)) {
        $raw = json_decode($raw, true) ?? [];
    } elseif (is_object($raw)) {
        $raw = json_decode(json_encode($raw), true) ?? [];
    }
    if (isset($raw['merge_variables']) && is_array($raw['merge_variables'])) {
        $raw = $raw['merge_variables'];
    } elseif (isset($raw['data']) && is_array($raw['data']) && !isset($raw['IDX_0']) && !isset($raw['ical']) && !isset($raw['properties'])) {
        $raw = $raw['data'];
    }

    $unwrapItem = function ($item) {
        for ($i = 0; $i < 4; $i++) {
            if (is_string($item)) {
                $decoded = json_decode($item, true);
                if (is_array($decoded)) {
                    $item = $decoded;
                    continue;
                }
                break;
            }
            if (is_object($item)) {
                $item = json_decode(json_encode($item), true) ?? [];
                continue;
            }
            if (!is_array($item) || isset($item['properties']) || isset($item['ical']) || isset($item['events'])) {
                break;
            }
            $moved = false;
            foreach (['merge_variables', 'data', 'payload'] as $w) {
                if (isset($item[$w])) {
                    $item = $item[$w];
                    $moved = true;
                    break;
                }
            }
            if (!$moved) {
                break;
            }
        }
        return is_array($item) ? $item : [];
    };

    $candidates = [];
    foreach (['IDX_0', 'IDX_1', 0, 1] as $k) {
        if (isset($raw[$k])) {
            $unwrapped = $unwrapItem($raw[$k]);
            if (!empty($unwrapped)) {
                $candidates[] = $unwrapped;
            }
        }
    }
    if (empty($candidates) && is_array($raw)) {
        $candidates[] = $unwrapItem($raw);
    }

    $calendarData = [];
    $weatherData = [];
    foreach ($candidates as $cand) {
        if (isset($cand['properties']['timeseries'])) {
            $weatherData = $cand;
        } elseif (isset($cand['ical']) || isset($cand['events'])) {
            $calendarData = $cand;
        }
    }

    // MCPS 2026-2027 Non-School Days
    $mcpsHolidays = [
        '2026-09-07' => 'LABOR DAY • NO SCHOOL',
        '2026-09-21' => 'NO SCHOOL • MCPS',
        '2026-10-16' => 'NO SCHOOL • MCPS',
        '2026-11-02' => 'NO SCHOOL • MCPS',
        '2026-11-03' => 'ELECTION DAY • NO SCHOOL',
        '2026-11-26' => 'THANKSGIVING • NO SCHOOL',
        '2026-11-27' => 'THANKSGIVING BREAK',
        '2026-12-24' => 'WINTER BREAK',
        '2026-12-25' => 'WINTER BREAK',
        '2026-12-28' => 'WINTER BREAK',
        '2026-12-29' => 'WINTER BREAK',
        '2026-12-30' => 'WINTER BREAK',
        '2026-12-31' => 'WINTER BREAK',
        '2027-01-01' => 'NEW YEAR • NO SCHOOL',
        '2027-01-18' => 'MLK JR. DAY • NO SCHOOL',
        '2027-01-25' => 'NO SCHOOL • MCPS',
        '2027-02-15' => 'PRESIDENTS DAY • NO SCHOOL',
        '2027-03-09' => 'NO SCHOOL • MCPS',
        '2027-03-26' => 'SPRING BREAK',
        '2027-03-29' => 'SPRING BREAK',
        '2027-03-30' => 'SPRING BREAK',
        '2027-03-31' => 'SPRING BREAK',
        '2027-04-01' => 'SPRING BREAK',
        '2027-04-02' => 'SPRING BREAK',
        '2027-04-12' => 'NO SCHOOL • MCPS',
        '2027-04-22' => 'NO SCHOOL • MCPS',
        '2027-05-17' => 'NO SCHOOL • MCPS',
        '2027-05-31' => 'MEMORIAL DAY • NO SCHOOL',
    ];

    if (isset($mcpsHolidays[$targetDateStr])) {
        $schoolBadge = $mcpsHolidays[$targetDateStr];
    } elseif ($targetDay->isWeekend()) {
        $schoolBadge = 'WEEKEND';
    } else {
        $schoolBadge = 'MCPS SCHOOL DAY';
    }

    // Parse Weather for Target Day (Met.no)
    $formatCondition = function ($symbolCode) {
        if (!is_string($symbolCode) || $symbolCode === '') {
            return '—';
        }
        $base = preg_replace('/_(day|night|polartwilight)$/', '', strtolower($symbolCode));
        $map = [
            'clearsky' => 'Clear Sky',
            'fair' => 'Mostly Clear',
            'partlycloudy' => 'Partly Cloudy',
            'cloudy' => 'Cloudy',
            'fog' => 'Foggy',
            'lightrain' => 'Light Rain',
            'rain' => 'Rain',
            'heavyrain' => 'Heavy Rain',
            'lightrainshowers' => 'Light Showers',
            'rainshowers' => 'Showers',
            'heavyrainshowers' => 'Heavy Showers',
            'lightrainandthunder' => 'Rain & Storm',
            'rainandthunder' => 'Storms',
            'heavyrainandthunder' => 'Heavy Storm',
            'lightsleet' => 'Light Sleet',
            'sleet' => 'Sleet',
            'lightsnow' => 'Light Snow',
            'snow' => 'Snow',
            'heavysnow' => 'Heavy Snow',
            'lightsnowshowers' => 'Snow Showers',
            'snowshowers' => 'Snow Showers',
        ];
        return $map[$base] ?? ucwords(str_replace(['_', '-'], ' ', $base));
    };

    $timeseries = data_get($weatherData, 'properties.timeseries', []);
    if (!is_array($timeseries)) {
        $timeseries = [];
    }

    $dayTempsF = [];
    $amTempF = null;
    $amCond = '—';
    $amBestDiff = 999;
    $pmTempF = null;
    $pmCond = '—';
    $pmBestDiff = 999;
    $mainSymbol = '';
    $dayPrecipMm = 0.0;

    foreach ($timeseries as $pt) {
        $timeRaw = data_get($pt, 'time');
        if (!$timeRaw) {
            continue;
        }
        try {
            $localPt = \Carbon\Carbon::parse($timeRaw)->timezone($tz);
        } catch (\Throwable $e) {
            continue;
        }

        if ($localPt->format('Y-m-d') !== $targetDateStr) {
            continue;
        }

        $tempC = data_get($pt, 'data.instant.details.air_temperature');
        $tempF = is_numeric($tempC) ? (int) round(($tempC * 1.8) + 32) : null;
        if ($tempF !== null) {
            $dayTempsF[] = $tempF;
        }

        $sym = data_get($pt, 'data.next_1_hours.summary.symbol_code')
            ?? data_get($pt, 'data.next_6_hours.summary.symbol_code')
            ?? '';

        // Accumulate daytime precipitation (6 AM - 8 PM)
        if ($localPt->hour >= 6 && $localPt->hour <= 20) {
            $p1 = data_get($pt, 'data.next_1_hours.details.precipitation_amount');
            if (is_numeric($p1)) {
                $dayPrecipMm += (float) $p1;
            }
        }

        // Closest point to 7:00 AM (Morning drop-off)
        $diffAm = abs($localPt->hour - 7);
        if ($diffAm < $amBestDiff && $tempF !== null) {
            $amBestDiff = $diffAm;
            $amTempF = $tempF;
            $amCond = $formatCondition($sym);
            if ($mainSymbol === '' && $sym !== '') {
                $mainSymbol = $sym;
            }
        }

        // Closest point to 3:00 PM / 15:00 (Afternoon pick-up)
        $diffPm = abs($localPt->hour - 15);
        if ($diffPm < $pmBestDiff && $tempF !== null) {
            $pmBestDiff = $diffPm;
            $pmTempF = $tempF;
            $pmCond = $formatCondition($sym);
            if ($sym !== '') {
                $mainSymbol = $sym;
            }
        }
    }

    $highF = !empty($dayTempsF) ? max($dayTempsF) : null;
    $lowF = !empty($dayTempsF) ? min($dayTempsF) : null;
    $dayPrecipIn = round($dayPrecipMm / 25.4, 2);
    $mainCond = $formatCondition($mainSymbol);

    // Determine Outfit / Gear Cue for Kids & Morning Commute
    $refMorning = $amTempF ?? $lowF;
    $refHigh = $highF ?? $pmTempF;
    $isSnow = ($dayPrecipIn >= 0.03) && ($refMorning !== null && $refMorning <= 33);
    $isRain = ($dayPrecipIn >= 0.03) && !$isSnow;

    if ($isSnow) {
        $gearTitle = 'Snow Gear & Boots';
        $gearSub = number_format($dayPrecipIn, 2) . '" precip expected';
    } elseif ($isRain) {
        $gearTitle = 'Pack Rain Jacket & Umbrella';
        $gearSub = number_format($dayPrecipIn, 2) . '" rain expected';
    } elseif ($refMorning !== null && $refMorning <= 36) {
        $gearTitle = 'Heavy Winter Coat & Hat';
        $gearSub = 'Chilly morning start';
    } elseif ($refMorning !== null && $refMorning <= 50) {
        $gearTitle = 'Warm Jacket for Morning';
        $gearSub = ($refHigh !== null && ($refHigh - $refMorning) >= 15)
            ? 'Warms up +' . ($refHigh - $refMorning) . '° by afternoon'
            : 'Cool start at drop-off';
    } elseif ($refMorning !== null && $refMorning <= 64) {
        $gearTitle = 'Light Jacket / Layers';
        $gearSub = ($refHigh !== null && ($refHigh - $refMorning) >= 15)
            ? 'Warms up +' . ($refHigh - $refMorning) . '° by afternoon'
            : 'Mild morning weather';
    } elseif ($refMorning !== null) {
        $gearTitle = 'Light & Comfy Clothes';
        $gearSub = 'Warm start tomorrow';
    } else {
        $gearTitle = 'Check Forecast in Morning';
        $gearSub = 'Weather data pending';
    }

    // Parse Calendar Events for Target Day
    $rawEvents = data_get($calendarData, 'ical', data_get($calendarData, 'events', []));
    if (!is_array($rawEvents)) {
        $rawEvents = [];
    }

    $dayEvents = [];
    foreach ($rawEvents as $ev) {
        if (!is_array($ev)) {
            continue;
        }
        $dtStart = (string) ($ev['DTSTART'] ?? $ev['start'] ?? '');
        $dtEnd = (string) ($ev['DTEND'] ?? $ev['end'] ?? '');
        if ($dtStart === '') {
            continue;
        }

        $isAllDay = (bool) ($ev['all_day'] ?? false) || (!str_contains($dtStart, 'T') && !str_contains($dtStart, ':'));
        try {
            if ($isAllDay) {
                $cleanStart = preg_replace('/(\.\d+)?Z$/', '', $dtStart);
                $evStart = \Carbon\Carbon::parse($cleanStart, $tz);
                $evEnd = $dtEnd !== ''
                    ? \Carbon\Carbon::parse(preg_replace('/(\.\d+)?Z$/', '', $dtEnd), $tz)
                    : $evStart->copy();
            } else {
                $evStart = \Carbon\Carbon::parse($dtStart, 'UTC')->timezone($tz);
                $evEnd = $dtEnd !== ''
                    ? \Carbon\Carbon::parse($dtEnd, 'UTC')->timezone($tz)
                    : $evStart->copy();
            }
        } catch (\Throwable $e) {
            continue;
        }

        // Include if event starts on targetDay OR spans across targetDay
        $overlaps = $evStart->lte($targetEnd) && $evEnd->gte($targetDay);
        if (!$overlaps) {
            continue;
        }

        $dayEvents[] = [
            'title' => trim((string) ($ev['SUMMARY'] ?? $ev['title'] ?? 'Untitled')),
            'location' => trim((string) ($ev['LOCATION'] ?? $ev['location'] ?? '')),
            'all_day' => $isAllDay,
            'time_label' => $isAllDay ? 'ALL DAY' : $evStart->format('g:i A'),
            'sort_ts' => $isAllDay ? 0 : $evStart->timestamp,
        ];
    }

    usort($dayEvents, fn ($a, $b) => $a['sort_ts'] <=> $b['sort_ts']);
    $totalEvents = count($dayEvents);
    $shownEvents = array_slice($dayEvents, 0, 4);
    $extraCount = max(0, $totalEvents - count($shownEvents));

    $symLow = strtolower($mainSymbol);
    $iconType = 'sun';
    if (str_contains($symLow, 'snow') || str_contains($symLow, 'sleet')) {
        $iconType = 'snow';
    } elseif (str_contains($symLow, 'rain') || str_contains($symLow, 'thunder')) {
        $iconType = 'rain';
    } elseif (str_contains($symLow, 'partly')) {
        $iconType = 'partly';
    } elseif (str_contains($symLow, 'cloud') || str_contains($symLow, 'fog')) {
        $iconType = 'cloud';
    }
@endphp

<div class="view view--{{ $size }}" style="width: 100%; height: 460px; max-height: 460px; padding: 0; margin: 0; background-color: #ffffff; color: #000000; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; box-sizing: border-box; overflow: hidden; display: flex; flex-direction: column;">

    <!-- Inverted Nighttime Header Bar -->
    <div style="background-color: #000000; color: #ffffff; padding: 11px 20px; display: flex; align-items: center; justify-content: space-between; box-sizing: border-box; flex-shrink: 0;">
        <div style="display: flex; align-items: center; gap: 12px;">
            <svg width="30" height="30" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M20.5 14.2A8.5 8.5 0 0 1 9.8 3.5a8.5 8.5 0 1 0 10.7 10.7Z" fill="#ffffff"/>
                <path d="M17.5 4.5v3M16 6h3" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round"/>
            </svg>
            <div style="display: flex; flex-direction: column; line-height: 1.1;">
                <span style="font-size: 11px; font-weight: 800; letter-spacing: 2px; opacity: 0.85;">GOODNIGHT • UP NEXT</span>
                <span style="font-size: 23px; font-weight: 900; letter-spacing: 0.6px; margin-top: 2px;">{{ $targetHeader }}</span>
            </div>
        </div>
        <div style="background-color: #ffffff; color: #000000; font-size: 12px; font-weight: 900; letter-spacing: 0.9px; padding: 5px 11px; border-radius: 3px;">
            {{ $schoolBadge }}
        </div>
    </div>

    <!-- Main Two-Column Content -->
    <div style="flex: 1; min-height: 0; display: flex; flex-direction: row; width: 100%; box-sizing: border-box; overflow: hidden;">

        <!-- Left Column: Tomorrow's Weather & Outfit Cue -->
        <div style="width: 335px; padding: 14px 18px 12px 20px; box-sizing: border-box; display: flex; flex-direction: column; justify-content: space-between; border-right: 3px solid #000000;">
            <div>
                <div style="font-size: 11px; font-weight: 900; letter-spacing: 1.3px; text-transform: uppercase; border-bottom: 2px solid #000000; padding-bottom: 4px; margin-bottom: 11px;">
                    Tomorrow's Weather
                </div>

                <!-- High / Low + Icon -->
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 11px;">
                    <div style="display: flex; flex-direction: column;">
                        <div style="font-size: 42px; font-weight: 900; line-height: 1; letter-spacing: -1px;">
                            {{ $highF !== null ? $highF . '°' : '—' }}
                            <span style="font-size: 24px; font-weight: 700;">/ {{ $lowF !== null ? $lowF . '°' : '—' }}</span>
                        </div>
                        <div style="font-size: 14px; font-weight: 800; margin-top: 4px;">
                            {{ $mainCond }}
                        </div>
                    </div>

                    <div style="width: 56px; height: 56px; display: flex; align-items: center; justify-content: center;">
                        @if($iconType === 'rain')
                            <svg width="56" height="56" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <path d="M18 34a11 11 0 0 1 21.5-3.5A9 9 0 0 1 52 39H18a7 7 0 0 1 0-14z" stroke="#000" stroke-width="3.2" fill="none" stroke-linejoin="round"/>
                                <path d="M24 46l-3 8M34 46l-3 8M44 46l-3 8" stroke="#000" stroke-width="3.2" stroke-linecap="round"/>
                            </svg>
                        @elseif($iconType === 'snow')
                            <svg width="56" height="56" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <path d="M18 34a11 11 0 0 1 21.5-3.5A9 9 0 0 1 52 39H18a7 7 0 0 1 0-14z" stroke="#000" stroke-width="3.2" fill="none" stroke-linejoin="round"/>
                                <circle cx="24" cy="49" r="2.5" fill="#000"/>
                                <circle cx="34" cy="52" r="2.5" fill="#000"/>
                                <circle cx="44" cy="49" r="2.5" fill="#000"/>
                            </svg>
                        @elseif($iconType === 'partly')
                            <svg width="56" height="56" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <circle cx="24" cy="24" r="8" stroke="#000" stroke-width="3"/>
                                <path d="M24 10v3M10 24h3M14 14l2.2 2.2M34 14l-2.2 2.2" stroke="#000" stroke-width="2.8" stroke-linecap="round"/>
                                <path d="M22 44a9 9 0 0 1 17.5-2.8A7.5 7.5 0 0 1 50 48H22a6 6 0 0 1 0-12z" fill="#fff" stroke="#000" stroke-width="3.2" stroke-linejoin="round"/>
                            </svg>
                        @elseif($iconType === 'cloud')
                            <svg width="56" height="56" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <path d="M16 42a12 12 0 0 1 23.5-3.5A9.5 9.5 0 0 1 53 47H16a7.5 7.5 0 0 1 0-15z" stroke="#000" stroke-width="3.2" fill="none" stroke-linejoin="round"/>
                            </svg>
                        @else
                            <svg width="56" height="56" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <circle cx="32" cy="32" r="11" stroke="#000" stroke-width="3.2"/>
                                <path d="M32 9v6M32 49v6M9 32h6M49 32h6M16 16l4 4M44 44l4 4M16 48l4-4M44 20l4-4" stroke="#000" stroke-width="3.2" stroke-linecap="round"/>
                            </svg>
                        @endif
                    </div>
                </div>

                <!-- 7 AM vs 3 PM Split Cards -->
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                    <div style="border: 2px solid #000000; border-radius: 4px; padding: 10px 10px; box-sizing: border-box;">
                        <div style="font-size: 11px; font-weight: 900; letter-spacing: 0.8px; text-transform: uppercase;">7 AM • Morning</div>
                        <div style="font-size: 30px; font-weight: 900; line-height: 1.1; margin-top: 4px;">{{ $amTempF !== null ? $amTempF . '°' : '—' }}</div>
                        <div style="font-size: 12px; font-weight: 700; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{{ $amCond }}</div>
                    </div>
                    <div style="border: 2px solid #000000; border-radius: 4px; padding: 10px 10px; box-sizing: border-box;">
                        <div style="font-size: 11px; font-weight: 900; letter-spacing: 0.8px; text-transform: uppercase;">3 PM • Pick-Up</div>
                        <div style="font-size: 30px; font-weight: 900; line-height: 1.1; margin-top: 4px;">{{ $pmTempF !== null ? $pmTempF . '°' : '—' }}</div>
                        <div style="font-size: 12px; font-weight: 700; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{{ $pmCond }}</div>
                    </div>
                </div>
            </div>

            <!-- Morning Prep / Gear Callout -->
            <div style="background-color: #000000; color: #ffffff; border-radius: 4px; padding: 10px 12px; box-sizing: border-box;">
                <div style="font-size: 10px; font-weight: 800; letter-spacing: 1.2px; text-transform: uppercase; opacity: 0.85;">Morning Prep</div>
                <div style="font-size: 16px; font-weight: 900; line-height: 1.2; margin-top: 2px;">{{ $gearTitle }}</div>
                <div style="font-size: 12px; font-weight: 600; margin-top: 2px; opacity: 0.9;">{{ $gearSub }}</div>
            </div>
        </div>

        <!-- Right Column: Tomorrow's Schedule -->
        <div style="flex: 1; padding: 14px 20px 12px 18px; box-sizing: border-box; display: flex; flex-direction: column;">
            <div style="display: flex; align-items: center; justify-content: space-between; border-bottom: 2px solid #000000; padding-bottom: 4px; margin-bottom: 11px;">
                <span style="font-size: 11px; font-weight: 900; letter-spacing: 1.3px; text-transform: uppercase;">Tomorrow's Schedule</span>
                <span style="font-size: 11px; font-weight: 800;">{{ $totalEvents }} {{ $totalEvents === 1 ? 'EVENT' : 'EVENTS' }}</span>
            </div>

            @if(!empty($shownEvents))
                <div style="display: flex; flex-direction: column; gap: 8px; flex: 1;">
                    @foreach($shownEvents as $ev)
                        <div style="border: 2px solid #000000; border-radius: 4px; padding: 8px 11px; display: flex; align-items: center; gap: 10px; box-sizing: border-box;">
                            <div style="min-width: 82px; text-align: center; background-color: {{ $ev['all_day'] ? '#000000' : '#ffffff' }}; color: {{ $ev['all_day'] ? '#ffffff' : '#000000' }}; border: 2px solid #000000; border-radius: 3px; padding: 4px 6px; font-size: 12px; font-weight: 900; letter-spacing: 0.4px; flex-shrink: 0;">
                                {{ $ev['time_label'] }}
                            </div>
                            <div style="flex: 1; min-width: 0; display: flex; flex-direction: column;">
                                <div style="font-size: 17px; font-weight: 900; line-height: 1.15; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                                    {{ $ev['title'] }}
                                </div>
                                @if($ev['location'] !== '')
                                    <div style="font-size: 12px; font-weight: 700; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                                        {{ $ev['location'] }}
                                    </div>
                                @endif
                            </div>
                        </div>
                    @endforeach

                    @if($extraCount > 0)
                        <div style="font-size: 12px; font-weight: 800; text-align: right; margin-top: auto;">
                            + {{ $extraCount }} more {{ $extraCount === 1 ? 'event' : 'events' }} scheduled
                        </div>
                    @endif
                </div>
            @else
                <div style="flex: 1; border: 2px dashed #000000; border-radius: 6px; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 20px;">
                    <div style="font-size: 20px; font-weight: 900;">Clear Schedule Tomorrow</div>
                    <div style="font-size: 13px; font-weight: 700; margin-top: 6px;">No calendar events on the books.</div>
                </div>
            @endif
        </div>

    </div>

    <!-- Calm Sleep Status Footer -->
    <div style="border-top: 2px solid #000000; padding: 6px 20px 8px 20px; display: flex; align-items: center; justify-content: space-between; font-size: 11px; font-weight: 800; letter-spacing: 0.8px; flex-shrink: 0;">
        <span>SLEEP MODE • DISPLAY PAUSED OVERNIGHT</span>
        <span>RESUMES AT {{ strtoupper($wakeLabel) }}</span>
    </div>

</div>
