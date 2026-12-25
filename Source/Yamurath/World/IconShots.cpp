// Vyfoti vsechny veci pro inventar do Saved/Ikony; zmensi a oreze je Tools/make_icons.py. Jmeno testu nezacina "Yamurath", aby nebezel s ostatnimi.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Combat/ArmorRow.h"
#include "Combat/WeaponRow.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SceneCapture2D.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "ImageUtils.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Tests/AutomationCommon.h"

namespace
{
	constexpr int32 IconPixels = 1024;

	struct FIconItem
	{
		FName Name;
		UStaticMesh* Static = nullptr;
		USkeletalMesh* Skeletal = nullptr;
		/** Kolik centimetru se vejde na obrazek, vyska stredu a natoceni k fotoaparatu */
		float Span = 100.0f;
		float Height = 0.0f;
		float Yaw = 0.0f;
		/** Jen material se stitem */
		bool bShieldOnly = false;
	};
}

class FIconCommand : public IAutomationLatentCommand
{
public:

	explicit FIconCommand(FAutomationTestBase* InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		ACombatPlayerController* PC = World ? Cast<ACombatPlayerController>(World->GetFirstPlayerController()) : nullptr;
		if (!PC || !PC->GetPawn())
		{
			return GetCurrentRunTime() > 60.0;
		}
		if (Items.IsEmpty())
		{
			Collect(World, PC);
		}

		// kazda vec dostane chvili na textury a pozu
		const double Now = World->GetTimeSeconds();
		if (!Model.IsValid())
		{
			Place(World, Items[Index]);
			Since = Now;
		}
		else if (Now - Since > 1.5)
		{
			Capture(World, Items[Index].Name.ToString());
			Model->Destroy();
			Model.Reset();
			return ++Index == Items.Num();
		}
		return false;
	}

private:

	void Collect(UWorld* World, ACombatPlayerController* PC)
	{
		PC->GetWeaponTable()->ForeachRow<FWeaponRow>(TEXT("Icons"), [this](const FName& RowName, const FWeaponRow& Row)
		{
			FIconItem& Item = Items.AddDefaulted_GetRef();
			Item.Name = RowName;
			Item.Static = Row.Mesh;
			Item.Span = 180.0f;
			Item.Yaw = 80.0f;
		});

		TMap<FName, USkeletalMesh*> Bodies;
		PC->GetArmorTable()->ForeachRow<FArmorRow>(TEXT("Icons"), [this, &Bodies](const FName& RowName, const FArmorRow& Row)
		{
			FIconItem Item;
			Item.Name = RowName;
			if (Row.Slot == EArmorSlot::Body)
			{
				Item.Skeletal = Row.Mesh.LoadSynchronous();
				Item.Span = 215.0f;
				Item.Height = 95.0f;
				Bodies.Add(RowName, Item.Skeletal);
				Items.Add(Item);
			}
			else if (Row.Slot == EArmorSlot::Helmet && Row.HeadMesh)
			{
				Item.Static = Row.HeadMesh;
				Item.Span = 60.0f;
				Item.Yaw = 35.0f;
				Items.Add(Item);
			}
		});

		// stity a boty se vyfoti primo z postav; tygr ma ocel, kovar drevo se zlatem
		USkeletalMesh* Smith = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/ParagonGreystone/Characters/Heroes/Greystone/Skins/Tough/Meshes/Greystone_Tough.Greystone_Tough"));
		const TPair<const TCHAR*, USkeletalMesh*> Shields[] = { { TEXT("WoodenShield"), Smith }, { TEXT("IronShield"), Bodies.FindRef(FName("Tiger")) }, { TEXT("DragonShield"), Bodies.FindRef(FName("Dragon")) } };
		for (const auto& Shield : Shields)
		{
			FIconItem& Item = Items.AddDefaulted_GetRef();
			Item.Name = Shield.Key;
			Item.Skeletal = Shield.Value;
			Item.bShieldOnly = true;
			Item.Span = 240.0f;
			Item.Height = 100.0f;
			Item.Yaw = 90.0f;
		}
		const TPair<const TCHAR*, USkeletalMesh*> Boots[] = { { TEXT("LeatherBoots"), Bodies.FindRef(FName("Radiant")) }, { TEXT("IronBoots"), Bodies.FindRef(FName("Tiger")) }, { TEXT("DragonBoots"), Bodies.FindRef(FName("Dragon")) } };
		for (const auto& Boot : Boots)
		{
			FIconItem& Item = Items.AddDefaulted_GetRef();
			Item.Name = Boot.Key;
			Item.Skeletal = Boot.Value;
			Item.Span = 90.0f;
			Item.Height = 27.0f;
			Item.Yaw = 25.0f;
		}

		const ACombatGameMode* Mode = World->GetAuthGameMode<ACombatGameMode>();
		const TPair<const TCHAR*, UStaticMesh*> Bottles[] = { { TEXT("HealthPotion"), Mode->HealthPotionMesh }, { TEXT("ManaPotion"), Mode->ManaPotionMesh } };
		for (const auto& Bottle : Bottles)
		{
			FIconItem& Item = Items.AddDefaulted_GetRef();
			Item.Name = Bottle.Key;
			Item.Static = Bottle.Value;
			Item.Span = 45.0f;
		}

		Camera = World->SpawnActor<ASceneCapture2D>();
		USceneCaptureComponent2D* Lens = Camera->GetCaptureComponent2D();
		Lens->bCaptureEveryFrame = false;
		Lens->bCaptureOnMovement = false;
		Lens->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
		Lens->FOVAngle = 15.0f;
		// stejna expozice jako ve hre
		Lens->PostProcessSettings.bOverride_AutoExposureMethod = true;
		Lens->PostProcessSettings.AutoExposureMethod = AEM_Histogram;
		Lens->PostProcessSettings.bOverride_AutoExposureMinBrightness = true;
		Lens->PostProcessSettings.AutoExposureMinBrightness = 1.0f;
		Lens->PostProcessSettings.bOverride_AutoExposureMaxBrightness = true;
		Lens->PostProcessSettings.AutoExposureMaxBrightness = 1.0f;
		Lens->PostProcessSettings.bOverride_AutoExposureBias = true;
		Lens->PostProcessSettings.AutoExposureBias = 0.0f;
		Lens->ShowFlags.SetFog(false);
		Lens->ShowFlags.SetAtmosphere(false);
		Lens->ShowFlags.SetBloom(false);
		Lens->ShowFlags.SetVignette(false);
		Color = UKismetRenderingLibrary::CreateRenderTarget2D(World, IconPixels, IconPixels, RTF_RGBA8_SRGB);
		Depth = UKismetRenderingLibrary::CreateRenderTarget2D(World, IconPixels, IconPixels, RTF_RGBA16f);
		Color->AddToRoot();
		Depth->AddToRoot();
	}

	void Place(UWorld* World, const FIconItem& Item)
	{
		// vysoko nad mapou; slunce sviti fotoaparatu pres rameno
		const FVector Spot(0.0f, 0.0f, 30000.0f);
		const FRotator View(-8.0f, 95.0f, 0.0f);
		// postavy i modely se divaji smerem +Y
		const FRotator Facing(0.0f, View.Yaw + 180.0f - 90.0f + Item.Yaw, 0.0f);
		FVector Middle(0.0f, 0.0f, Item.Height);

		if (Item.Skeletal)
		{
			ASkeletalMeshActor* Actor = World->SpawnActor<ASkeletalMeshActor>(Spot, Facing);
			USkeletalMeshComponent* Mesh = Actor->GetSkeletalMeshComponent();
			Mesh->SetSkeletalMesh(Item.Skeletal);
			Mesh->SetForcedLOD(1);
			// hlavni kamera ho nevidi, jinak by se poza ani schovane kosti nespocitaly
			Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			Mesh->PlayAnimation(LoadObject<UAnimSequence>(nullptr, TEXT("/Game/ParagonGreystone/Characters/Heroes/Greystone/Animations/Idle.Idle")), false);
			Mesh->SetPlayRate(0.0f);
			Mesh->HideBoneByName(FName("sword_bottom"), PBO_None);

			const TArray<FSkeletalMaterial>& Slots = Item.Skeletal->GetMaterials();
			for (int32 Slot = 0; Slot < Slots.Num(); ++Slot)
			{
				const FString Name = (Slots[Slot].MaterialSlotName.ToString() + (Slots[Slot].MaterialInterface ? Slots[Slot].MaterialInterface->GetName() : FString())).ToLower();
				bool bShow = Name.Contains(TEXT("shield")) || Name.Contains(TEXT("weapon"));
				if (!Item.bShieldOnly)
				{
					bShow = true;
					for (const TCHAR* Skin : { TEXT("flesh_head"), TEXT("headskin"), TEXT("tough_head"), TEXT("hairsheets"), TEXT("_hair"), TEXT("eye"), TEXT("mouth"), TEXT("tear"), TEXT("lash"), TEXT("teeth"), TEXT("stoned") })
					{
						bShow &= !Name.Contains(Skin);
					}
				}
				Mesh->ShowMaterialSection(Slot, Slot, bShow, 0);
			}
			if (!Item.bShieldOnly)
			{
				Mesh->HideBoneByName(FName("head"), PBO_None);
				Mesh->HideBoneByName(FName("shield_inner"), PBO_None);
				Mesh->HideBoneByName(FName("shield_outer"), PBO_None);
			}
			Mesh->PrestreamTextures(30.0f, true);
			Model = Actor;
		}
		else
		{
			AStaticMeshActor* Actor = World->SpawnActorDeferred<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(Facing, Spot));
			Actor->SetMobility(EComponentMobility::Movable);
			Actor->GetStaticMeshComponent()->SetStaticMesh(Item.Static);
			Actor->GetStaticMeshComponent()->SetForcedLodModel(1);
			// pruhledny zar se do fotky nedostane, cepel se vyfoti jako pevna
			const int32 Blade = Item.Static ? Item.Static->GetStaticMaterials().IndexOfByPredicate([](const FStaticMaterial& Slot) { return Slot.MaterialSlotName.ToString().Contains(TEXT("Energy")); }) : INDEX_NONE;
			if (Blade != INDEX_NONE)
			{
				UMaterialInstanceDynamic* Solid = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")), Actor);
				Solid->SetVectorParameterValue(FName("Color"), FLinearColor(0.12f, 0.5f, 1.0f));
				Actor->GetStaticMeshComponent()->SetMaterial(Blade, Solid);
			}
			Actor->FinishSpawning(FTransform(Facing, Spot));
			Actor->GetStaticMeshComponent()->PrestreamTextures(30.0f, true);
			Middle = FVector(0.0f, 0.0f, Item.Static ? Item.Static->GetBounds().Origin.Z : 0.0f);
			Model = Actor;
		}

		const float Distance = Item.Span / (2.0f * FMath::Tan(FMath::DegreesToRadians(7.5f)));
		Camera->SetActorLocationAndRotation(Spot + Middle - View.Vector() * Distance, View);
		Camera->GetCaptureComponent2D()->ShowOnlyActors = { Model.Get() };
		Limit = Distance + 1000.0f;
	}

	void Capture(UWorld* World, const FString& Name)
	{
		USceneCaptureComponent2D* Lens = Camera->GetCaptureComponent2D();
		Lens->TextureTarget = Color;
		Lens->CaptureSource = SCS_FinalColorLDR;
		Lens->CaptureScene();
		Lens->TextureTarget = Depth;
		Lens->CaptureSource = SCS_SceneDepth;
		Lens->CaptureScene();

		TArray<FColor> Pixels;
		TArray<FLinearColor> Depths;
		Color->GameThread_GetRenderTargetResource()->ReadPixels(Pixels);
		Depth->GameThread_GetRenderTargetResource()->ReadLinearColorPixels(Depths);
		int32 Solid = 0;
		for (int32 Pixel = 0; Pixel < Pixels.Num(); ++Pixel)
		{
			// svitici cepel hloubku nema, jeji okraj urci jas na cernem pozadi
			const FColor Lit = Pixels[Pixel];
			Pixels[Pixel].A = Depths.IsValidIndex(Pixel) && Depths[Pixel].R < Limit ? 255 : FMath::Clamp(3 * (FMath::Max3(Lit.R, Lit.G, Lit.B) - 40), 0, 255);
			Solid += Pixels[Pixel].A > 127;
		}
		Test->AddInfo(FString::Printf(TEXT("ikona %s: %.1f %% plochy"), *Name, 100.0f * Solid / Pixels.Num()));
		Test->TestTrue(Name + TEXT(" je na obrazku"), Solid > 5000 && Solid < Pixels.Num() * 0.95f);

		TArray64<uint8> Png;
		FImageUtils::PNGCompressImageArray(IconPixels, IconPixels, Pixels, Png);
		FFileHelper::SaveArrayToFile(Png, *(FPaths::ProjectSavedDir() / TEXT("Ikony") / Name + TEXT(".png")));
	}

	FAutomationTestBase* Test;
	TArray<FIconItem> Items;
	TWeakObjectPtr<AActor> Model;
	TWeakObjectPtr<ASceneCapture2D> Camera;
	UTextureRenderTarget2D* Color = nullptr;
	UTextureRenderTarget2D* Depth = nullptr;
	double Since = 0.0;
	float Limit = 0.0f;
	int32 Index = 0;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FIconTest, "Ikony.Vyfotit", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FIconTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(TEXT("/Game/Metin/Maps/Lvl_World"), true);
	ADD_LATENT_AUTOMATION_COMMAND(FIconCommand(this));
	return true;
}

#endif
