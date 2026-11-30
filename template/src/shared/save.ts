/** What one player's profile stores. Each feature that persists data adds a field here. */
export interface PlayerSave {
	readonly coins: number;
}

export const DEFAULT_SAVE: PlayerSave = { coins: 0 };
