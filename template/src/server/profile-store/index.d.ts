/**
 * Types for init.luau: ProfileStore by loleris, unmodified from https://github.com/MadStudioRoblox/ProfileStore at 45c9847
 * (Apache-2.0, see LICENSE). Its header documents every member. The npm package stops at November 2024, where a
 * MessagingService error escapes StartSessionAsync and the player can't load their data on that server again.
 */

interface Signal<T extends unknown[] = []> {
	Connect(listener: (...args: T) => void): { Disconnect(): void };
	Wait(): LuaTuple<T>;
}

export interface Profile<T extends object> {
	Data: T;
	readonly LastSavedData: T;
	readonly FirstSessionTime: number;
	readonly SessionLoadCount: number;
	readonly Session?: { readonly PlaceId: number; readonly JobId: string };
	RobloxMetaData: object;
	readonly UserIds: readonly number[];
	readonly KeyInfo: DataStoreKeyInfo;
	readonly OnSave: Signal;
	readonly OnLastSave: Signal<[reason: "Manual" | "External" | "Shutdown"]>;
	readonly OnSessionEnd: Signal;
	readonly OnAfterSave: Signal<[lastSavedData: T]>;
	readonly ProfileStore: Store<T>;
	readonly Key: string;
	IsActive(): boolean;
	Reconcile(): void;
	EndSession(): void;
	AddUserId(userId: number): void;
	RemoveUserId(userId: number): void;
	MessageHandler(handler: (message: unknown, processed: () => void) => void): void;
	Save(): void;
	SetAsync(): void;
}

export interface Store<T extends object> {
	readonly Mock: Omit<Store<T>, "Mock">;
	readonly Name: string;
	StartSessionAsync(key: string, params?: { Cancel?: () => boolean; Steal?: boolean }): Profile<T> | undefined;
	MessageAsync(key: string, message: object): boolean;
	GetAsync(key: string, version?: string): Profile<T> | undefined;
	VersionQuery(
		key: string,
		sortDirection?: Enum.SortDirection,
		minDate?: DateTime | number,
		maxDate?: DateTime | number,
	): { NextAsync(): Profile<T> | undefined };
	RemoveAsync(key: string): boolean;
}

export const IsClosing: boolean;
export const IsCriticalState: boolean;
export const OnError: Signal<[message: string, storeName: string, key: string]>;
export const OnOverwrite: Signal<[storeName: string, key: string]>;
export const OnCriticalToggle: Signal<[isCritical: boolean]>;
export const DataStoreState: "NotReady" | "NoInternet" | "NoAccess" | "Access";
export function New<T extends object>(storeName: string, template?: T): Store<T>;
export function SetConstant(
	name:
		| "AUTO_SAVE_PERIOD"
		| "LOAD_REPEAT_PERIOD"
		| "FIRST_LOAD_REPEAT"
		| "SESSION_STEAL"
		| "ASSUME_DEAD"
		| "START_SESSION_TIMEOUT"
		| "CRITICAL_STATE_ERROR_COUNT"
		| "CRITICAL_STATE_ERROR_EXPIRE"
		| "CRITICAL_STATE_EXPIRE"
		| "MAX_MESSAGE_QUEUE",
	value: number,
): void;
