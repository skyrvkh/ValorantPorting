using System;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json.Linq;
using ValorantPorting.AppUtils;

namespace ValorantPorting.Services.Endpoints;

// Keeps the mappings (and AES key) usable after game patches. Local data comes first:
// 1. a mapping generated from the installed game executable with UsmapGen (no network),
// 2. the AES key from Mappings/aes.key, else the built-in key (no network),
// 3. uedb.dev only when no local mapping can be generated or used,
// 4. the newest local *.usmap as the last resort.
public static class UedbMappings
{
    private const string GameApiUrl = "https://uedb.dev/api/games/valorant";
    private const string CdnRoot = "https://data.uedb.dev/";
    private const string FallbackAesKey = "0x4BE71AF2459CF83899EC9DC2CB60E22AC4B3047E0211034BBABE9D174C069DD6";

    public static string AesKey { get; private set; } = FallbackAesKey;

    // the version of the mappings in use ("VALORANT_13.08", "VALORANT_local_... (local)"), or the local file's
    // name when no mapping could be generated or downloaded
    public static string? LoadedVersion { get; private set; }

    public static async Task<string?> ResolveMappingsAsync(string mappingsDir, string? paksDirectory,
        CancellationToken cancellationToken = default)
    {
        Directory.CreateDirectory(mappingsDir);

        // The key is local: an optional Mappings/aes.key, else the built-in key. No HTTP request is made for it.
        var localKey = LocalMappings.ReadLocalAesKey(mappingsDir);
        AesKey = localKey ?? FallbackAesKey;

        // 1. a mapping for this exact game build, generated locally if needed. This is the normal path: a game
        //    patch never waits for uedb.dev.
        try
        {
            if (await LocalMappings.EnsureMappingAsync(mappingsDir, paksDirectory, cancellationToken) is { } local)
            {
                LoadedVersion = $"{Path.GetFileName(local)} (local)";
                AppLog.Information($"Using local mappings: {Path.GetFileName(local)}.");
                return local;
            }
        }
        catch (Exception ex)
        {
            AppLog.Warning($"Could not prepare local mappings ({ex.Message}); checking uedb.dev.");
        }

        // 2. uedb.dev, only as a fallback (no usmapgen in this build, executable not found, generation failed).
        try
        {
            using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(20) };
            var game = JObject.Parse(await http.GetStringAsync(GameApiUrl, cancellationToken));
            var latest = game["versions"]?.Children<JObject>()
                .Where(v => v["mappings"]?.HasValues == true)
                .OrderBy(v => v.Value<DateTime?>("updated") ?? DateTime.MinValue)
                .LastOrDefault();

            if (latest is not null)
            {
                var key = latest.Value<string>("mainAesKey");
                if (localKey is null && !string.IsNullOrWhiteSpace(key)) AesKey = key;

                var mappings = latest["mappings"]!.Children<JObject>().ToList();
                var mapping = mappings.FirstOrDefault(m => m.Value<string>("compressionType") == "ZStandard") ?? mappings[0];
                var cdnPath = mapping.Value<string>("cdnPath")!;
                var hash = mapping.Value<string>("fileHash");
                var version = latest.Value<string>("versionString");
                var target = Path.Combine(mappingsDir, Path.GetFileName(cdnPath));

                if (File.Exists(target) && HashMatches(await File.ReadAllBytesAsync(target, cancellationToken), hash))
                {
                    AppLog.Information($"Downloaded mappings are up to date ({version}).");
                    LoadedVersion = version;
                    return target;
                }

                AppLog.Information($"Downloading mappings for {version} from uedb.dev...");
                var bytes = await http.GetByteArrayAsync(CdnRoot + cdnPath, cancellationToken);
                if (HashMatches(bytes, hash))
                {
                    await File.WriteAllBytesAsync(target, bytes, cancellationToken);
                    AppLog.Information($"Mappings updated to {version}.");
                    LoadedVersion = version;
                    return target;
                }

                AppLog.Warning($"Downloaded mappings for {version} failed the checksum check and were discarded.");
            }
        }
        catch (Exception ex)
        {
            AppLog.Warning($"Could not check uedb.dev for new mappings ({ex.Message}). Using the newest local mappings instead.");
        }

        // 3. last resort: the newest local mapping, whatever its version.
        var fallback = new DirectoryInfo(mappingsDir).GetFiles("*.usmap")
            .Where(f => !f.Name.EndsWith(".tmp.usmap", StringComparison.OrdinalIgnoreCase))
            .OrderByDescending(f => f.LastWriteTimeUtc)
            .FirstOrDefault();
        LoadedVersion = fallback?.Name;
        return fallback?.FullName;
    }

    // A game file failed to read (CUE4Parse's ParserException): almost always Valorant updated and the mappings in
    // use are older than its files, so a local mapping is generated (or newer mappings downloaded) and used straight
    // away (no restart); otherwise the user is told the mappings for this patch aren't out yet.
    private static int checkedAfterError;

    public static void CheckAfterReadError(string mappingsDir)
    {
        if (Interlocked.Exchange(ref checkedAfterError, 1) == 1) return;
        Task.Run(async () =>
        {
            var before = LoadedVersion;
            AppLog.Warning("A game file couldn't be read: checking local mappings and uedb.dev (Valorant may have been updated)...");
            var paksDirectory = AppSettings.Current?.ArchivePath;
            var path = await ResolveMappingsAsync(mappingsDir, paksDirectory);
            var reached = LoadedVersion != null && !LoadedVersion.EndsWith(".usmap", StringComparison.OrdinalIgnoreCase);
            string message;
            if (path != null && reached && LoadedVersion != before)
            {
                AppVM.CUE4ParseVM.Provider.MappingsContainer = new CUE4Parse.MappingsProvider.Usmap.FileUsmapTypeMappingsProvider(path);
                AppLog.Information($"Now using the mappings for {LoadedVersion}.");
                message = $"Valorant was updated, so some of its files couldn't be read with the old mappings ({before}).\n\n" +
                          $"The mappings for the new version ({LoadedVersion}) are used now: export again.";
            }
            else if (reached)
            {
                // the newest mappings are already in use: either they aren't out for this patch yet, or Valorant's own
                // files are the problem (wrong folder, not updated, or an update that didn't install properly)
                GameInstallCheck.Explain("Some game files couldn't be read",
                    first: $"The newest mappings ({LoadedVersion}) are already in use. If Valorant was updated, restart the app " +
                           "later so it can generate or download mappings for the new build. Otherwise:");
                return;
            }
            else
            {
                message = "Some game files couldn't be read: Valorant was probably updated, and no local or downloaded mappings " +
                          "could be prepared.\n\nCheck your internet connection and restart the app.";
            }
            System.Windows.Application.Current?.Dispatcher.BeginInvoke(() =>
                AdonisUI.Controls.MessageBox.Show(message, "Valorant was updated", AdonisUI.Controls.MessageBoxButton.OK,
                    AdonisUI.Controls.MessageBoxImage.Warning));
        });
    }

    private static bool HashMatches(byte[] data, string? expectedSha256) =>
        string.IsNullOrEmpty(expectedSha256) ||
        Convert.ToHexString(SHA256.HashData(data)).Equals(expectedSha256, StringComparison.OrdinalIgnoreCase);
}

// Watches the log for game files that failed to read (see UedbMappings.CheckAfterReadError)
public class ReadErrorWatch(string mappingsDir) : Serilog.Core.ILogEventSink
{
    public void Emit(Serilog.Events.LogEvent logEvent)
    {
        if (logEvent.Level < Serilog.Events.LogEventLevel.Error) return;
        for (var error = logEvent.Exception; error != null; error = error.InnerException)
        {
            if (error is CUE4Parse.UE4.Exceptions.ParserException)
            {
                UedbMappings.CheckAfterReadError(mappingsDir);
                return;
            }
        }
    }
}
