using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using CUE4Parse.UE4.Assets.Exports;
using CUE4Parse.UE4.Objects.Engine;
using Newtonsoft.Json;
using ValorantPorting;
using ValorantPorting.AppUtils;
using ValorantPorting.Export;
using ValorantPorting.Export.Blender;
using ValorantPorting.Services;
using ValorantPorting.ViewModels;

internal static class MatrixExport
{
    private const string Assets = @"C:\Users\WH04M1\AppData\Local\Temp\opencode\gold-export\Assets";
    private const string OutDir = @"C:\Users\WH04M1\AppData\Local\Temp\opencode\gold-export\matrix";

    private const string TpPsa = @"C:\Users\WH04M1\AppData\Local\Temp\opencode\tejo-fixture\Assets\ShooterGame\Content\Characters\_Core\3P\Anims\0575_TP_Core_Idle_LB.psa";
    private const string TpUpperPsa = @"C:\Users\WH04M1\AppData\Local\Temp\opencode\tejo-fixture\Assets\ShooterGame\Content\Characters\_Core\3P\Anims\0575_TP_Core_Idle_UB.psa";
    private const string FpPsa = @"C:\Users\WH04M1\AppData\Local\Temp\opencode\tejo-fixture\Assets\ShooterGame\Content\Characters\_Core\1P\Anims\Rifle\0363_FP_Core_Rifle_Idle_Pose.psa";

    private record Pair(string Name, string AgentPackage, string AgentClass, string GunPackage, string GunClass, string ChromaPackage, string ChromaClass);

    private static readonly Pair[] Pairs =
    {
        new("Jett_VandalGold", "ShooterGame/Content/Characters/Wushu/Wushu_PrimaryAsset", "Wushu_PrimaryAsset_C",
            "ShooterGame/Content/Equippables/Guns/Rifles/AK/Hellfire/AK_Hellfire_PrimaryAsset", "AK_Hellfire_PrimaryAsset_C",
            "ShooterGame/Content/Equippables/Guns/Rifles/AK/Hellfire/Chromas/v3/AK_Hellfire_v3_PrimaryAsset", "AK_Hellfire_v3_PrimaryAsset_C"),
        new("Raze_PhantomHellfire", "ShooterGame/Content/Characters/Clay/Clay_PrimaryAsset", "Clay_PrimaryAsset_C",
            "ShooterGame/Content/Equippables/Guns/Rifles/Carbine/Hellfire/Carbine_Hellfire_PrimaryAsset", "Carbine_Hellfire_PrimaryAsset_C",
            "ShooterGame/Content/Equippables/Guns/Rifles/Carbine/Hellfire/Chromas/v3/Carbine_Hellfire_v3_PrimaryAsset", "Carbine_Hellfire_v3_PrimaryAsset_C"),
        new("Kayo_SheriffAntares", "ShooterGame/Content/Characters/Grenadier/Grenadier_PrimaryAsset", "Grenadier_PrimaryAsset_C",
            "ShooterGame/Content/Equippables/Guns/Sidearms/Revolver/Antares2/Revolver_Antares2_PrimaryAsset", "Revolver_Antares2_PrimaryAsset_C",
            "ShooterGame/Content/Equippables/Guns/Sidearms/Revolver/Antares2/Chromas/v3/Revolver_Antares2_v3_PrimaryAsset", "Revolver_Antares2_v3_PrimaryAsset_C"),
        new("Tejo_OperatorDragon", "ShooterGame/Content/Characters/Cashew/Cashew_PrimaryAsset", "Cashew_PrimaryAsset_C",
            "ShooterGame/Content/Equippables/Guns/SniperRifles/Boltsniper/Dragon/BoltSniper_Dragon_PrimaryAsset", "BoltSniper_Dragon_PrimaryAsset_C",
            "ShooterGame/Content/Equippables/Guns/SniperRifles/Boltsniper/Dragon/Chromas/Red/BoltSniper_Dragon_Red_PrimaryAsset", "BoltSniper_Dragon_Red_PrimaryAsset_C"),
        new("Tejo_JudgeCyberknight", "ShooterGame/Content/Characters/Cashew/Cashew_PrimaryAsset", "Cashew_PrimaryAsset_C",
            "ShooterGame/Content/Equippables/Guns/Shotguns/AutoShotgun/Cyberknight/AutoShotgun_Cyberknight_PrimaryAsset", "AutoShotgun_Cyberknight_PrimaryAsset_C",
            "ShooterGame/Content/Equippables/Guns/Shotguns/AutoShotgun/Cyberknight/Chromas/v3/AutoShotgun_Cyberknight_v3_PrimaryAsset", "AutoShotgun_Cyberknight_v3_PrimaryAsset_C"),
    };

    private static UBlueprintGeneratedClass LoadClass(CUE4Parse.FileProvider.AbstractFileProvider provider, string package, string name)
        => provider.LoadPackageObject<UBlueprintGeneratedClass>(package + "." + name);

    private static UObject LoadPrimary(CUE4Parse.FileProvider.AbstractFileProvider provider, string package, string name)
        => LoadClass(provider, package, name)?.ClassDefaultObject.Load();

    public static async Task<int> Run(CUE4ParseViewModel vm)
    {
        Directory.CreateDirectory(OutDir);
        var provider = vm.Provider;
        foreach (var pair in Pairs)
        {
            Console.WriteLine("PAIR " + pair.Name);
            var agentAsset = LoadPrimary(provider, pair.AgentPackage, pair.AgentClass);
            var gunAsset = LoadPrimary(provider, pair.GunPackage, pair.GunClass);
            var chroma = LoadClass(provider, pair.ChromaPackage, pair.ChromaClass);
            if (agentAsset == null || gunAsset == null || chroma == null)
            {
                Console.WriteLine("MISSING " + pair.Name + " agent=" + (agentAsset != null) + " gun=" + (gunAsset != null) + " chroma=" + (chroma != null));
                continue;
            }

            Console.WriteLine("AGENT_DEBUG " + agentAsset.Name + " props=" + agentAsset.Properties.Count);
            Console.WriteLine("  PROPS " + string.Join(",", agentAsset.Properties.Select(p => p.Name.Text)));
            var characterObject = agentAsset.GetOrDefault<UObject>("Character");
            Console.WriteLine("  CHARACTER " + (characterObject?.Name ?? "null") + " :: " + (characterObject?.ExportType ?? "null"));
            var characterAsset = characterObject is UBlueprintGeneratedClass characterClass
                ? characterClass.ClassDefaultObject.Load()
                : characterObject;
            if (characterAsset != null)
                Console.WriteLine("  CHARACTER_PROPS " + string.Join(",", characterAsset.Properties.Select(p => p.Name.Text)));
            if (characterAsset == null)
            {
                Console.WriteLine("MISSING_CHARACTER " + pair.Name);
                continue;
            }
            var agentData = await ExportData.Create(characterAsset, EAssetType.Character, agentAsset,
                new ExportChoices(null, ECharacterModels.FirstPerson | ECharacterModels.ThirdPerson), agentAsset);
            var gunData = await ExportData.Create(gunAsset, EAssetType.Weapon, chroma,
                new ExportChoices(4, ECharacterModels.All), gunAsset);
            agentData.Name = pair.Name + " Agent";
            gunData.Name = pair.Name + " Gun";
            Console.WriteLine("EXPORTED " + pair.Name + " agentParts=" + agentData.Parts.Count + " gunParts=" + gunData.Parts.Count);

            foreach (var view in new[] { ("tp", "agent:TP", false), ("fp", "agent:FP", true) })
            {
                var steps = new List<object>();
                steps.Add(new Dictionary<string, object>
                {
                    ["AssetsRoot"] = Assets,
                    ["Data"] = agentData,
                    ["Settings"] = new BlenderExportSettings
                    {
                        ReorientBones = true,
                        FirstPersonCamera = view.Item3,
                        SceneRole = "agent",
                        AnimationFilterKey = "agent|Characters/" + pair.AgentPackage.Split('/')[3] + "/|" + pair.AgentPackage.Split('/')[3],
                    },
                });
                steps.Add(new Dictionary<string, object>
                {
                    ["AssetsRoot"] = Assets,
                    ["Data"] = gunData,
                    ["Settings"] = new BlenderExportSettings
                    {
                        ReorientBones = false,
                        SceneRole = "gun",
                        SceneTarget = view.Item2,
                    },
                });
                if (view.Item1 == "tp")
                {
                    steps.Add(new Dictionary<string, object>
                    {
                        ["AssetsRoot"] = Assets,
                        ["Data"] = new Dictionary<string, object>
                        {
                            ["Name"] = "TP_Core_Idle", ["Type"] = "Animation", ["AnimationPath"] = TpPsa,
                            ["UpperAnimationPath"] = TpUpperPsa, ["Repeat"] = 1, ["Mode"] = "Replace",
                        },
                        ["Settings"] = new Dictionary<string, object> { ["SceneTarget"] = "agent:TP" },
                    });
                }
                else
                {
                    steps.Add(new Dictionary<string, object>
                    {
                        ["AssetsRoot"] = Assets,
                        ["Data"] = new Dictionary<string, object>
                        {
                            ["Name"] = "FP_Core_Rifle_Idle_Pose", ["Type"] = "Animation", ["AnimationPath"] = FpPsa,
                            ["Repeat"] = 1, ["Mode"] = "Replace",
                        },
                        ["Settings"] = new Dictionary<string, object> { ["SceneTarget"] = "agent:FP" },
                    });
                }

                var scene = new Dictionary<string, object>
                {
                    ["AssetsRoot"] = Assets,
                    ["Data"] = new Dictionary<string, object>
                    {
                        ["Name"] = pair.Name + " " + view.Item1.ToUpperInvariant(),
                        ["Type"] = "Scene",
                        ["Steps"] = steps,
                    },
                };
                var path = Path.Combine(OutDir, pair.Name + "_" + view.Item1 + ".json");
                File.WriteAllText(path, JsonConvert.SerializeObject(scene, Formatting.Indented));
                Console.WriteLine("WROTE " + path);
            }
        }
        return 0;
    }
}
