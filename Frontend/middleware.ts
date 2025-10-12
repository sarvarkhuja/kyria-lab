import { NextResponse, type NextRequest } from "next/server";

export async function middleware(request: NextRequest) {
	const { pathname } = request.nextUrl;

	/*
	 * Playwright starts the dev server and requires a 200 status to
	 * begin the tests, so this ensures that the tests can start
	 */
	if (pathname.startsWith("/ping")) {
		return new Response("pong", { status: 200 });
	}

	// Allow access to login and register pages
	if (pathname.startsWith("/login") || pathname.startsWith("/register")) {
		return NextResponse.next();
	}

	// Allow API routes to handle their own authentication
	if (pathname.startsWith("/api/")) {
		return NextResponse.next();
	}

	// For JWT auth with localStorage, we can't check the token on the server side
	// The AuthProvider will handle redirecting to login if no token exists
	// This allows the client-side auth to work properly
	return NextResponse.next();
}

export const config = {
	matcher: [
		"/",
		"/chat/:id",
		"/login",
		"/register",

		/*
		 * Match all request paths except for the ones starting with:
		 * - _next/static (static files)
		 * - _next/image (image optimization files)
		 * - favicon.ico, sitemap.xml, robots.txt (metadata files)
		 */
		"/((?!_next/static|_next/image|favicon.ico|sitemap.xml|robots.txt|images).*)",
	],
};
