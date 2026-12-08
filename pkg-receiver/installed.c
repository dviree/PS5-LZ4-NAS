/* installed (PS5-LZ4 NAS): what is already on the PS5, for the page's
 * "Installed" / "On PS5" marks. GET /api/installed answers
 *   {"apps":[{"id":"CUSA00001","ver":"01.06","patch":true},...],
 *    "files":[{"path":"/data/homebrew/x.exfat","size":N},...]}
 * apps: the folders in /user/app (version from the app's param.sfo or
 * param.json, where one is found); patch: /user/patch/<id> exists; also
 * "name", "base" (the game's own version), "patch_ver" and "dlc" (the
 * folders in /user/addcont/<id>) for the page's Uninstall tab; files:
 * what is in the homebrew folders the page copies images to. */

static int
inst_read(const char *file, char *buf, size_t sz)
{
	int f = open(file, O_RDONLY);
	ssize_t n;

	if (f < 0)
		return -1;
	n = read(f, buf, sz - 1);
	close(f);
	if (n <= 0)
		return -1;
	buf[n] = 0;
	return (int)n;
}

/* a string key (APP_VER, TITLE) from a param.sfo */
static int
inst_sfo_key(const char *file, const char *key, char *out, size_t sz)
{
	static unsigned char b[65536];
	int n = inst_read(file, (char *)b, sizeof(b));
	uint32_t keys, data, cnt, i;

	if (n < 0x14 || memcmp(b, "\0PSF", 4) != 0)
		return -1;
	memcpy(&keys, b + 0x08, 4);
	memcpy(&data, b + 0x0C, 4);
	memcpy(&cnt, b + 0x10, 4);
	for (i = 0; i < cnt && 0x14 + i * 16 + 16 <= (uint32_t)n; i++) {
		const unsigned char *e = b + 0x14 + i * 16;
		uint16_t koff;
		uint32_t len, doff;

		memcpy(&koff, e, 2);
		memcpy(&len, e + 4, 4);
		memcpy(&doff, e + 12, 4);
		if (keys + koff >= (uint32_t)n ||
		    strcmp((const char *)b + keys + koff, key) != 0)
			continue;
		if (data + doff + len > (uint32_t)n || len == 0)
			return -1;
		snprintf(out, sz, "%.*s", (int)strnlen((const char *)b + data + doff, len),
		    (const char *)b + data + doff);
		return 0;
	}
	return -1;
}

/* a string key (contentVersion, the first titleName) from a PS5 param.json */
static int
inst_json_key(const char *file, const char *key, char *out, size_t sz)
{
	static char b[65536];
	char k[40], *p, *q;

	snprintf(k, sizeof(k), "\"%s\"", key);
	if (inst_read(file, b, sizeof(b)) < 0 || !(p = strstr(b, k)))
		return -1;
	if (!(p = strchr(p + strlen(k), ':')) || !(p = strchr(p, '"')) || !(q = strchr(p + 1, '"')))
		return -1;
	snprintf(out, sz, "%.*s", (int)(q - p - 1), p + 1);
	return 0;
}

/* the first of these files that has the key; %s is the title ID */
static void
inst_meta(const char *const *dirs, size_t n, const char *id, int name, char *out, size_t sz)
{
	char file[256];
	size_t i;

	out[0] = 0;
	for (i = 0; i < n; i++) {
		snprintf(file, sizeof(file), dirs[i], id, "param.sfo");
		if (inst_sfo_key(file, name ? "TITLE" : "APP_VER", out, sz) == 0)
			return;
		snprintf(file, sizeof(file), dirs[i], id, "param.json");
		if (inst_json_key(file, name ? "titleName" : "contentVersion", out, sz) == 0)
			return;
	}
}

static const char *const inst_cur[] = { "/system_data/priv/appmeta/%s/%s",
    "/user/appmeta/%s/%s", "/user/app/%s/sce_sys/%s" };
static const char *const inst_base[] = { "/user/app/%s/sce_sys/%s" };
static const char *const inst_pat[] = { "/user/patch/%s/sce_sys/%s" };

static void
installed_api(int fd)
{
	static const char *dirs[] = { "/data/homebrew", "/mnt/usb0/homebrew",
	    "/mnt/usb1/homebrew", "/mnt/ext0/homebrew", "/mnt/ext1/homebrew" };
	size_t cap = 1024 * 1024, off = 0, i;
	char *j = malloc(cap), ver[32], esc[600], file[600];
	DIR *dp;
	struct dirent *de;
	struct stat st;
	int first = 1;

	if (!j) {
		send_text(fd, "error:out of memory");
		return;
	}
	off += snprintf(j + off, cap - off, "{\"apps\":[");
	if ((dp = opendir("/user/app"))) {
		while ((de = readdir(dp)) != NULL && off < cap - 8192) {
			char base[32], pver[32], name[160], nesc[400];
			int patch, firstd = 1;
			DIR *ad;
			struct dirent *ae;

			if (strlen(de->d_name) != 9 || de->d_name[0] == '.')
				continue;
			inst_meta(inst_cur, 3, de->d_name, 0, ver, sizeof(ver));
			json_escape(ver, esc, sizeof(esc));
			inst_meta(inst_cur, 3, de->d_name, 1, name, sizeof(name));
			json_escape(name, nesc, sizeof(nesc));
			inst_meta(inst_base, 1, de->d_name, 0, base, sizeof(base));
			snprintf(file, sizeof(file), "/user/patch/%s", de->d_name);
			patch = stat(file, &st) == 0;
			pver[0] = 0;
			if (patch)
				inst_meta(inst_pat, 1, de->d_name, 0, pver, sizeof(pver));
			off += snprintf(j + off, cap - off,
			    "%s{\"id\":\"%s\",\"ver\":\"%s\",\"patch\":%s,\"name\":\"%s\","
			    "\"base\":\"%.16s\",\"patch_ver\":\"%.16s\",\"dlc\":[",
			    first ? "" : ",", de->d_name, esc, patch ? "true" : "false", nesc,
			    strchr(base, '"') ? "" : base, strchr(pver, '"') ? "" : pver);
			snprintf(file, sizeof(file), "/user/addcont/%s", de->d_name);
			if ((ad = opendir(file))) {
				while ((ae = readdir(ad)) != NULL && off < cap - 4096) {
					if (ae->d_name[0] == '.')
						continue;
					json_escape(ae->d_name, esc, sizeof(esc));
					off += snprintf(j + off, cap - off, "%s\"%s\"", firstd ? "" : ",", esc);
					firstd = 0;
				}
				closedir(ad);
			}
			off += snprintf(j + off, cap - off, "]}");
			first = 0;
		}
		closedir(dp);
	}
	off += snprintf(j + off, cap - off, "],\"files\":[");
	first = 1;
	for (i = 0; i < sizeof(dirs) / sizeof(dirs[0]); i++) {
		if (!(dp = opendir(dirs[i])))
			continue;
		while ((de = readdir(dp)) != NULL && off < cap - 1024) {
			if (de->d_name[0] == '.')
				continue;
			snprintf(file, sizeof(file), "%s/%s", dirs[i], de->d_name);
			if (stat(file, &st) != 0)
				continue;
			json_escape(file, esc, sizeof(esc));
			off += snprintf(j + off, cap - off,
			    "%s{\"path\":\"%s\",\"size\":%lld,\"dir\":%s}",
			    first ? "" : ",", esc, (long long)st.st_size,
			    S_ISDIR(st.st_mode) ? "true" : "false");
			first = 0;
		}
		closedir(dp);
	}
	snprintf(j + off, cap - off, "]}");
	send_json(fd, j);
	free(j);
}

/* GET /api/df?path=/mnt/usb0 : {"ok":true,"total":N,"free":N} for any drive
 * (pkg-receiver's own /api/space covers /data only). */
static void
df_api(int fd, const char *path)
{
	char p[256], out[160];
	struct statvfs sv;

	if (!query_param(path, "path", p, sizeof(p)) || p[0] != '/' || strstr(p, "..") ||
	    (strncmp(p, "/data", 5) != 0 && strncmp(p, "/mnt/", 5) != 0 && strncmp(p, "/user", 5) != 0)) {
		send_json(fd, "{\"ok\":false,\"error\":\"bad path\"}");
		return;
	}
	if (statvfs(p, &sv) != 0) {
		send_json(fd, "{\"ok\":false,\"error\":\"no such drive\"}");
		return;
	}
	snprintf(out, sizeof(out), "{\"ok\":true,\"total\":%llu,\"free\":%llu}",
	    (unsigned long long)sv.f_blocks * sv.f_frsize,
	    (unsigned long long)sv.f_bavail * sv.f_frsize);
	send_json(fd, out);
}

/* POST /api/uninstall?tid=PPSA01234 : unregister a title from the home
 * screen (sceAppInstUtilAppUnInstall), e.g. after its game folder was
 * deleted. The page's own launcher can't be removed this way. */
typedef int (*uninstall_fn)(const char *);

static int
uninst_tid(int fd, const char *path, char *tid, size_t sz)
{
	int i;

	if (!query_param(path, "tid", tid, sz) || strlen(tid) != 9) {
		send_json(fd, "{\"ok\":false,\"error\":\"bad title id\"}");
		return -1;
	}
	for (i = 0; i < 9; i++)
		if (!((tid[i] >= 'A' && tid[i] <= 'Z') || (tid[i] >= '0' && tid[i] <= '9'))) {
			send_json(fd, "{\"ok\":false,\"error\":\"bad title id\"}");
			return -1;
		}
	return 0;
}

static void
uninstall_api(int fd, const char *path)
{
	char tid[16], out[160];
	uninstall_fn f;
	int rc;

	if (uninst_tid(fd, path, tid, sizeof(tid)) != 0)
		return;
	if (!strcmp(tid, "PKGS12800")) {
		send_json(fd, "{\"ok\":false,\"error\":\"that is this page's launcher\"}");
		return;
	}
	if (installer_init() != 0) {
		send_json(fd, "{\"ok\":false,\"error\":\"AppInstUtil not available\"}");
		return;
	}
	f = (uninstall_fn)dlsym(g_applib, "sceAppInstUtilAppUnInstall");
	if (!f) {
		send_json(fd, "{\"ok\":false,\"error\":\"sceAppInstUtilAppUnInstall not found\"}");
		return;
	}
	rc = f(tid);
	snprintf(out, sizeof(out), "{\"ok\":%s,\"rc\":\"0x%08X\"}", rc == 0 ? "true" : "false", (unsigned)rc);
	send_json(fd, out);
}

/* POST /api/uninstall-patch?tid=PPSA01234 : remove a game's installed
 * update, so the game is back at its own version; and
 * POST /api/uninstall-addcont?tid=PPSA01234&label=ABCDEFGHIJKLMNOP : remove
 * one DLC (its folder name in /user/addcont/<tid>). Saves are not touched.
 * The AppInstUtil names and arguments are not documented: the answer says
 * which one was used ("fn") and its return code. */
typedef int (*uninstall2_fn)(const char *, const char *);

static void
uninstall_patch_api(int fd, const char *path)
{
	static const char *names[] = { "sceAppInstUtilAppUnInstallPat",
	    "sceAppInstUtilAppUnInstallPatch" };
	char tid[16], out[200];
	uninstall_fn f = NULL;
	size_t i;
	int rc;

	if (uninst_tid(fd, path, tid, sizeof(tid)) != 0)
		return;
	if (installer_init() != 0) {
		send_json(fd, "{\"ok\":false,\"error\":\"AppInstUtil not available\"}");
		return;
	}
	for (i = 0; i < sizeof(names) / sizeof(names[0]) && !f; i++)
		f = (uninstall_fn)dlsym(g_applib, names[i]);
	if (!f) {
		send_json(fd, "{\"ok\":false,\"error\":\"no patch uninstall function in AppInstUtil\"}");
		return;
	}
	rc = f(tid);
	snprintf(out, sizeof(out), "{\"ok\":%s,\"rc\":\"0x%08X\",\"fn\":\"%s\"}",
	    rc == 0 ? "true" : "false", (unsigned)rc, names[i - 1]);
	send_json(fd, out);
}

static void
uninstall_addcont_api(int fd, const char *path)
{
	char tid[16], label[40], out[200];
	uninstall2_fn f;
	size_t i, n;
	int rc;

	if (uninst_tid(fd, path, tid, sizeof(tid)) != 0)
		return;
	if (!query_param(path, "label", label, sizeof(label)) || !(n = strlen(label)) || n > 36) {
		send_json(fd, "{\"ok\":false,\"error\":\"bad DLC label\"}");
		return;
	}
	for (i = 0; i < n; i++)
		if (!((label[i] >= 'A' && label[i] <= 'Z') || (label[i] >= 'a' && label[i] <= 'z') ||
		    (label[i] >= '0' && label[i] <= '9') || label[i] == '-' || label[i] == '_')) {
			send_json(fd, "{\"ok\":false,\"error\":\"bad DLC label\"}");
			return;
		}
	if (installer_init() != 0) {
		send_json(fd, "{\"ok\":false,\"error\":\"AppInstUtil not available\"}");
		return;
	}
	f = (uninstall2_fn)dlsym(g_applib, "sceAppInstUtilAppUnInstallAddcont");
	if (!f) {
		send_json(fd, "{\"ok\":false,\"error\":\"sceAppInstUtilAppUnInstallAddcont not found\"}");
		return;
	}
	rc = f(tid, label);
	snprintf(out, sizeof(out), "{\"ok\":%s,\"rc\":\"0x%08X\",\"fn\":\"sceAppInstUtilAppUnInstallAddcont\"}",
	    rc == 0 ? "true" : "false", (unsigned)rc);
	send_json(fd, out);
}
