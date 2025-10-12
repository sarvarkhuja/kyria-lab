// This file is no longer used - auth logic moved to client-side with AuthContext
// Keeping for backward compatibility during migration

export interface LoginActionState {
	status: "idle" | "in_progress" | "success" | "failed" | "invalid_data";
}

export interface RegisterActionState {
	status:
		| "idle"
		| "in_progress"
		| "success"
		| "failed"
		| "user_exists"
		| "invalid_data";
}
