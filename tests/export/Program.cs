using System;
using System.IO;
using System.Threading.Tasks;
using Newtonsoft.Json;
using ValorantPorting;
using ValorantPorting.AppUtils;
using ValorantPorting.Export;
using ValorantPorting.Export.Blender;
using ValorantPorting.Services;
using ValorantPorting.ViewModels;

internal static class Program
{
    private static async Task<int> Main()
    {
        var outDir = @"C:\Users\WH04M1\AppData\Local\Temp\opencode\gold-export";
        Directory.SetCurrentDirectory(outDir);
        Directory.CreateDirectory(Path.Combine(outDir, "Assets"));

        var paks = @"F:\Riot Games\VALORANT\live\ShooterGame\Content\Paks";
        AppSettings.Current = new AppSettings
        {
            ArchivePath = paks,
            InstallType = EInstallType.Local,
        };
        Console.WriteLine("PAKS " + AppSettings.Current.ArchivePath);

        var vm = new CUE4ParseViewModel(paks, EInstallType.Local);
        ApplicationService.AppVM.CUE4ParseVM = vm;
        await vm.Initialize();
        if (vm.Provider == null)
        {
            Console.WriteLine("NO_PROVIDER");
            return 2;
        }

        if (Environment.GetCommandLineArgs().Contains("matrix"))
            return await MatrixExport.Run(vm);

        if (Environment.GetCommandLineArgs().Contains("special"))
            return await MatrixExport.RunSpecial(vm);

        if (Environment.GetCommandLineArgs().Contains("listcore"))
        {
            foreach (var key in vm.Provider.Files.Keys
                         .Where(k => k.Contains("Characters/_Core/1P/Anims/", StringComparison.OrdinalIgnoreCase) ||
                                     k.Contains("Characters/_Core/3P/Anims/", StringComparison.OrdinalIgnoreCase))
                         .OrderBy(k => k))
                Console.WriteLine("CORE " + key);
            return 0;
        }

        if (Environment.GetCommandLineArgs().Contains("listall"))
        {
            var commandLine = Environment.GetCommandLineArgs();
            var filter = commandLine.SkipWhile(a => a != "listall").Skip(1).FirstOrDefault() ?? "Characters/Wushu/";
            foreach (var key in vm.Provider.Files.Keys
                         .Where(k => k.Contains(filter, StringComparison.OrdinalIgnoreCase))
                         .OrderBy(k => k))
                Console.WriteLine("ALL " + key);
            return 0;
        }

        if (Environment.GetCommandLineArgs().Contains("list"))
        {
            foreach (var key in vm.Provider.Files.Keys
                         .Where(k => k.Contains("PrimaryAsset", StringComparison.OrdinalIgnoreCase))
                         .Where(k => k.Contains("Equippables/Guns/", StringComparison.OrdinalIgnoreCase) ||
                                     k.Contains("Characters/", StringComparison.OrdinalIgnoreCase))
                         .OrderBy(k => k))
                Console.WriteLine("ASSET " + key);
            return 0;
        }

        const string basePath = "ShooterGame/Content/Equippables/Guns/Rifles/AK/Hellfire/AK_Hellfire_PrimaryAsset";
        const string goldPath = "ShooterGame/Content/Equippables/Guns/Rifles/AK/Hellfire/Chromas/v3/AK_Hellfire_v3_PrimaryAsset";
        foreach (var packagePath in new[] { basePath, goldPath })
        {
            Console.WriteLine("PACKAGE " + packagePath);
            foreach (var export in vm.Provider.LoadPackageObjects(packagePath))
                Console.WriteLine("  EXPORT " + export.Name + " :: " + export.ExportType);
        }
        var baseClass = vm.Provider.LoadPackageObject<CUE4Parse.UE4.Objects.Engine.UBlueprintGeneratedClass>(
            basePath + ".AK_Hellfire_PrimaryAsset_C");
        var gold = vm.Provider.LoadPackageObject<CUE4Parse.UE4.Objects.Engine.UBlueprintGeneratedClass>(
            goldPath + ".AK_Hellfire_v3_PrimaryAsset_C");
        var baseAsset = baseClass?.ClassDefaultObject.Load();
        Console.WriteLine("BASE " + (baseAsset?.ExportType ?? "null") + " GOLD " + (gold?.ExportType ?? "null"));
        if (baseAsset == null || gold == null)
        {
            Console.WriteLine("ASSET_LOAD_FAILED");
            return 3;
        }

        var data = await ExportData.Create(baseAsset, EAssetType.Weapon, gold,
            new ExportChoices(4, ECharacterModels.All), baseAsset);
        var settings = new BlenderExportSettings
        {
            ReorientBones = false,
            SceneRole = "gun",
            SceneTarget = "agent:TP",
            AnimationFilterKey = "weapon|Equippables/Guns/Rifles/AK/|Primordium Vandal",
        };
        var message = BlenderService.ExportMessage(data, settings);
        var json = JsonConvert.SerializeObject(message);
        var path = Path.Combine(outDir, "gold-gun.json");
        File.WriteAllText(path, json);
        Console.WriteLine("WROTE " + path + " bytes=" + json.Length + " parts=" + data.Parts.Count);
        Console.WriteLine("ASSETS " + App.AssetsFolder.FullName);
        return 0;
    }
}
