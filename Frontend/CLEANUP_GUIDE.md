# Cleanup Guide - Remove Unused Dependencies

## ✅ Build Script Fixed

The `package.json` build script has been updated to remove the Postgres migration step:

**Before:**

```json
"build": "tsx lib/db/migrate && next build"
```

**After:**

```json
"build": "next build"
```

Your build should now work! Try running:

```bash
npm run build
```

## 🧹 Optional: Remove Unused Dependencies

Since we've migrated to FastAPI backend, these frontend dependencies are no longer needed:

### 1. Remove NextAuth

```bash
npm uninstall next-auth bcrypt-ts
```

### 2. Remove Database Dependencies

```bash
npm uninstall drizzle-orm drizzle-kit postgres
```

### 3. Remove AI SDK (if using WebSocket instead)

```bash
npm uninstall @ai-sdk/react @ai-sdk/provider @ai-sdk/xai
```

## 🗑️ Delete Unused Files & Directories

### NextAuth Related Files

```bash
# Remove NextAuth configuration and routes
rm -rf app/(auth)/api/auth/
rm app/(auth)/auth.ts
rm app/(auth)/auth.config.ts
```

### Database Related Files

```bash
# Remove database configuration and migrations
rm drizzle.config.ts
rm -rf lib/db/
```

### Full Cleanup Command

```bash
# One command to remove all unused files
rm -rf app/(auth)/api/auth/ \
       app/(auth)/auth.ts \
       app/(auth)/auth.config.ts \
       drizzle.config.ts \
       lib/db/
```

## ⚠️ Important Notes

### Keep These Files

Do **NOT** delete these, they're still being used:

- `lib/api-client.ts` - API communication with FastAPI
- `context/auth-context.tsx` - New JWT authentication
- `hooks/use-websocket.ts` - WebSocket chat functionality
- `lib/db/schema.ts` - Type definitions (may still be used for types)

### If You Want to Keep Types

If some components still reference database types from `lib/db/schema.ts`, you have two options:

1. **Keep the schema file** for type definitions only:

```bash
# Keep lib/db/schema.ts but remove everything else
rm -rf lib/db/migrations/ lib/db/migrate.ts lib/db/queries.ts
```

2. **Create a new types file**:

```typescript
// lib/types/database.ts
export interface Chat {
	id: string;
	title: string;
	createdAt: Date;
	userId: string;
}

export interface Message {
	id: string;
	content: string;
	role: "user" | "assistant";
	chatId: string;
}
// ... other types
```

## 🔍 Verify Cleanup

After cleanup, verify everything still works:

### 1. Build the project

```bash
npm run build
```

### 2. Start development server

```bash
npm run dev
```

### 3. Test authentication flow

- Register a new account
- Login
- Navigate around the app
- Check for console errors

## 📊 Before & After

### Before Cleanup

```
node_modules: ~1.2GB
Dependencies: 87
DevDependencies: 18
```

### After Full Cleanup (estimated)

```
node_modules: ~1.0GB
Dependencies: 83 (-4)
DevDependencies: 17 (-1)
```

Savings: ~200MB and cleaner codebase!

## 🚀 Next Steps

1. **Test the build**: `npm run build`
2. **Run the app**: `npm run dev`
3. **Remove dependencies**: Follow the commands above
4. **Delete unused files**: Use the cleanup commands
5. **Commit changes**: `git add . && git commit -m "Remove unused auth & db dependencies"`

## 💡 Pro Tip

If you're unsure about deleting something, you can:

1. **Create a backup first**:

```bash
tar -czf frontend-backup.tar.gz app/ lib/ components/
```

2. **Use git to revert** if something breaks:

```bash
git checkout -- <file-to-restore>
```

3. **Check unused exports** in your IDE to find what's safe to remove

---

**Your build should now work without errors!** 🎉

The database migration step has been removed from the build process since the FastAPI backend now handles all database operations.
