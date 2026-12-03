export interface User { id: number; email: string; name: string; role: string }
export interface Chat { id: number; title: string; updated_at: string }
export interface Source {
  source: string; title: string; category: string; similarity_score: number; snippet: string;
}
export interface Message {
  id: number; role: "user" | "assistant"; content: string; sources: Source[] | null; created_at: string;
}
export interface SavedLocation {
  id: number; name: string; country: string; latitude: number; longitude: number;
}
export interface GeoResult {
  name: string; country: string; latitude: number; longitude: number; display_name: string;
}
export interface CurrentWeather {
  temperature_2m: number; apparent_temperature: number; relative_humidity_2m: number;
  wind_speed_10m: number; wind_direction_10m: number; weather_code: number;
  weather_description: string; surface_pressure: number; precipitation: number;
  uv_index: number | null; is_day: number | null;
}
export interface CurrentAirQuality {
  pm2_5: number | null; pm10: number | null; pm2_5_status: string; pm10_status: string;
  [key: string]: number | string | null;
}
export interface HourlyWeather { times: string[]; temperature: number[]; humidity: number[]; wind_speed: number[] }
export interface HourlyAirQuality { times: string[]; pm2_5: number[]; pm10: number[]; ozone: number[]; [k: string]: unknown }
