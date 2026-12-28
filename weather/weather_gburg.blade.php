@props(['size' => 'full'])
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
        if (!is_array($payload) || array_key_exists('properties', $payload)) {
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

    $timeseries = data_get($payload, 'properties.timeseries', []);
    if (!is_array($timeseries)) {
        $timeseries = [];
    }

    $formatCondition = function ($symbolCode) {
        if (!is_string($symbolCode) || $symbolCode === '') {
            return '—';
        }
        $base = preg_replace('/_(day|night|polartwilight)$/', '', strtolower($symbolCode));
        $map = [
            'clearsky' => 'Clear Sky',
            'fair' => 'Fair',
            'partlycloudy' => 'Partly Cloudy',
            'cloudy' => 'Cloudy',
            'fog' => 'Fog',
            'lightrain' => 'Light Rain',
            'rain' => 'Rain',
            'heavyrain' => 'Heavy Rain',
            'lightrainshowers' => 'Light Showers',
            'rainshowers' => 'Rain Showers',
            'heavyrainshowers' => 'Heavy Showers',
            'lightrainandthunder' => 'Light Rain & Storm',
            'rainandthunder' => 'Rain & Storm',
            'heavyrainandthunder' => 'Heavy Storm',
            'lightsleet' => 'Light Sleet',
            'sleet' => 'Sleet',
            'heavysleet' => 'Heavy Sleet',
            'lightsnow' => 'Light Snow',
            'snow' => 'Snow',
            'heavysnow' => 'Heavy Snow',
            'lightsnowshowers' => 'Snow Showers',
            'snowshowers' => 'Snow Showers',
            'heavysnowshowers' => 'Heavy Snow',
        ];
        if (isset($map[$base])) {
            return $map[$base];
        }
        return ucwords(str_replace(['_', '-'], ' ', $base));
    };

    $nowPoint = data_get($timeseries, 0, []);
    $currC = data_get($nowPoint, 'data.instant.details.air_temperature');
    $currF = is_numeric($currC) ? round(($currC * 1.8) + 32) : null;
    $currHumidity = data_get($nowPoint, 'data.instant.details.relative_humidity');
    $currCond = $formatCondition(
        data_get($nowPoint, 'data.next_1_hours.summary.symbol_code')
        ?? data_get($nowPoint, 'data.next_6_hours.summary.symbol_code')
    );

    $tempsC = collect($timeseries)
        ->take(24)
        ->pluck('data.instant.details.air_temperature')
        ->filter(fn ($v) => is_numeric($v));
    $highF = $tempsC->isNotEmpty() ? round(($tempsC->max() * 1.8) + 32) : null;
    $lowF = $tempsC->isNotEmpty() ? round(($tempsC->min() * 1.8) + 32) : null;

    $precipMmNow = data_get($nowPoint, 'data.next_1_hours.details.precipitation_amount', 0);
    $precipInNow = is_numeric($precipMmNow) ? round($precipMmNow / 25.4, 2) : 0;
    $isSnowNow = $currF !== null && $currF <= 32;

    $indices = [6, 12, 18, 23];

    $localNoonTs = now()->timezone('America/New_York')->setTime(12, 0)->timestamp;
    // Replace with your latitude and longitude
    $sunInfo = date_sun_info($localNoonTs, 38.9072, -77.0369);
    $sunriseLabel = is_int($sunInfo['sunrise'] ?? null)
        ? \Carbon\Carbon::createFromTimestamp($sunInfo['sunrise'], 'America/New_York')->format('g:i A')
        : '—';
    $sunsetLabel = is_int($sunInfo['sunset'] ?? null)
        ? \Carbon\Carbon::createFromTimestamp($sunInfo['sunset'], 'America/New_York')->format('g:i A')
        : '—';
@endphp

<x-trmnl::view size="{{$size}}" style="width: 800px; height: 480px; background-color: #ffffff; color: #000000; font-family: sans-serif;">
    <x-trmnl::layout class="layout--col p--4" style="gap: 0;">

        <div class="grid grid--cols-3 mb--4 pb--4" style="border-bottom: 4px solid #000000; width: 100%;">
            <div class="col--span-1">
                <div class="value value--xxlarge text--bold" style="font-size: 72px; line-height: 1; color: #000000;">{{ $currF !== null ? $currF . '°' : '—' }}</div>
                <div class="label--bold mt--1" style="font-size: 14px; color: #000000; text-transform: uppercase; letter-spacing: 0.5px;">Current Temp</div>
            </div>

            <div class="col--span-1 col--center text--center flex flex--col justify--center items--center">
                <div class="value value--large text--bold" style="font-size: 36px; color: #000000;">
                    {{ $highF !== null ? $highF . '°' : '—' }} <span style="font-weight: 400; color: #444444;">/</span> {{ $lowF !== null ? $lowF . '°' : '—' }}
                </div>
                <div class="label--bold mt--1" style="font-size: 14px; color: #000000; text-transform: uppercase; letter-spacing: 0.5px;">24-Hr High / Low</div>
            </div>

            <div class="col--span-1 col--end text--right flex flex--col justify--center items--end">
                <div class="value value--large text--bold" style="font-size: 24px; color: #000000; line-height: 1.15;">
                    {{ $currCond }}
                </div>
                @if($precipInNow > 0)
                    <div style="font-size: 16px; font-weight: 900; margin-top: 4px; background-color: #000000; color: #ffffff; padding: 2px 7px; border-radius: 2px; line-height: 1.1;">
                        {{ number_format($precipInNow, 2) }}" {{ $isSnowNow ? 'Snow' : 'Rain' }} (1h)
                    </div>
                @else
                    <div class="label--bold mt--1" style="font-size: 14px; color: #000000; text-transform: uppercase; letter-spacing: 0.5px;">
                        Humidity {{ is_numeric($currHumidity) ? round($currHumidity) . '%' : '—' }}
                    </div>
                @endif
            </div>
        </div>

        <div class="flex items--center justify--between w--full mb--2" style="width: 100%;">
            <div class="text--bold" style="font-size: 14px; color: #000000; letter-spacing: 1px; text-transform: uppercase;">24-Hour Timeline</div>
            <div class="text--bold" style="font-size: 14px; color: #000000; letter-spacing: 0.5px; text-transform: uppercase; white-space: nowrap;">
                Sunrise {{ $sunriseLabel }} <span style="margin: 0 6px; font-weight: 400;">•</span> Sunset {{ $sunsetLabel }}
            </div>
        </div>

        <div class="grid grid--cols-4 gap--medium w--full">
            @foreach($indices as $idx)
                @php
                    $point = data_get($timeseries, $idx);
                    $timeRaw = data_get($point, 'time');
                    $timeLabel = $timeRaw ? \Carbon\Carbon::parse($timeRaw)->timezone('America/New_York')->format('g A') : '—';

                    $tempC = data_get($point, 'data.instant.details.air_temperature');
                    $tempF = is_numeric($tempC) ? round(($tempC * 1.8) + 32) : null;

                    $cond = $formatCondition(
                        data_get($point, 'data.next_6_hours.summary.symbol_code')
                        ?? data_get($point, 'data.next_1_hours.summary.symbol_code')
                    );

                    $amountMm = data_get($point, 'data.next_6_hours.details.precipitation_amount', 0);
                    $amountIn = is_numeric($amountMm) ? round($amountMm / 25.4, 2) : 0;

                    $isSnow = $tempF !== null && $tempF <= 32;
                    $typeLabel = $isSnow ? 'Snow' : 'Rain';
                @endphp

                <div class="flex flex--col items--center p--2" style="border: 2px solid #000000; background-color: {{ $loop->even ? '#f4f4f4' : '#ffffff' }}; border-radius: 4px; height: 145px; width: 100%; box-sizing: border-box;">

                    <div class="label--bold text--center" style="font-size: 15px; color: #000000; padding-bottom: 2px; border-bottom: 1px solid #000000; margin-bottom: 6px; width: 100%;">
                        {{ $timeLabel }}
                    </div>

                    <div class="text--bold text--center" style="font-size: 32px; color: #000000; line-height: 1; margin-bottom: 6px; width: 100%;">
                        {{ $tempF !== null ? $tempF . '°' : '—' }}
                    </div>

                    <div class="flex flex--col items--center text--center" style="width: 100%; gap: 2px;">
                        <span style="font-size: 13px; font-weight: 800; color: #000000; line-height: 1.15;">
                            {{ $cond }}
                        </span>

                        @if($amountIn > 0)
                            <div style="font-size: 13px; font-weight: 900; margin-top: 3px; background-color: #000000; color: #ffffff; padding: 1px 6px; border-radius: 2px; line-height: 1.1;">
                                {{ number_format($amountIn, 2) }}" {{ $typeLabel }}
                            </div>
                        @endif
                    </div>

                </div>
            @endforeach
        </div>

    </x-trmnl::layout>

    <x-trmnl::title-bar
        title="Local Weather"
        instance="Updated: {{ now()->timezone('America/New_York')->format('M d, g:i A') }}"
        style="background-color: #000000; color: #ffffff; font-weight: bold;"/>
</x-trmnl::view>