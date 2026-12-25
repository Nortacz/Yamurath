// Herni test otevrene mapy: monstra, zkusenosti, loot, lektvary, skilly, kameny Metin a menu.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Combat/ArmorRow.h"
#include "Combat/MetinHudWidget.h"
#include "Combat/QuestRow.h"
#include "Combat/SInventoryPanel.h"
#include "Combat/STalkPanel.h"
#include "Combat/SkillsComponent.h"
#include "Combat/SMetinMenu.h"
#include "Misc/ConfigUtilities.h"
#include "GameFramework/HUD.h"
#include "Combat/StatsComponent.h"
#include "CombatCharacter.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Blueprint/UserWidget.h"
#include "Components/WidgetComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "Scalability.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"
#include "UObject/UObjectIterator.h"
#include "World/LootPickup.h"
#include "World/MetinAnim.h"
#include "World/MetinStone.h"
#include "World/Monster.h"
#include "World/MonsterPack.h"
#include "World/Smith.h"
#include "World/VoiceRow.h"
#include "World/TestMouse.h"
#include "Yamurath.h"

namespace
{
	const TCHAR* WorldMap = TEXT("/Game/Metin/Maps/Lvl_World");

	void Shot(const FString& Name)
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("PlayTest") / Name + TEXT(".png"), true, false);
	}

	void Teleport(ACombatCharacter* Player, const FVector& Place, float Yaw)
	{
		Player->TeleportTo(AMonster::FindGround(Player->GetWorld(), Place) + FVector(0.0f, 0.0f, 95.0f), FRotator(0.0f, Yaw, 0.0f), false, true);
		Player->GetController()->SetControlRotation(FRotator(-22.0f, Yaw, 0.0f));
	}

	template <class T>
	int32 Count(UWorld* World)
	{
		int32 Result = 0;
		for (TActorIterator<T> It(World); It; ++It)
		{
			++Result;
		}
		return Result;
	}

	template <class T>
	void DestroyAll(UWorld* World)
	{
		for (TActorIterator<T> It(World); It; ++It)
		{
			It->Destroy();
		}
	}

	ASmith* FindPerson(UWorld* World, FName Id)
	{
		for (TActorIterator<ASmith> It(World); It; ++It)
		{
			if (It->Id == Id)
			{
				return *It;
			}
		}
		return nullptr;
	}

	/** Metry na mape na souradnice sveta; Z je vyska nad terenem, stavby a stromy se nepocitaji */
	FVector OnGround(UWorld* World, const FVector& Meters)
	{
		FVector Point = Meters * 100.0f;
		TArray<FHitResult> Hits;
		World->LineTraceMultiByObjectType(Hits, Point + FVector(0, 0, 20000), Point - FVector(0, 0, 20000), FCollisionObjectQueryParams(ECC_WorldStatic));
		for (const FHitResult& Hit : Hits)
		{
			const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Hit.GetComponent());
			if (Mesh && Mesh->GetStaticMesh() && Mesh->GetStaticMesh()->GetName().StartsWith(TEXT("SM_Terrain")))
			{
				Point.Z += Hit.Location.Z;
				break;
			}
		}
		return Point;
	}

	UStatsComponent* StatsOf(const AActor* Actor)
	{
		return Actor ? Actor->FindComponentByClass<UStatsComponent>() : nullptr;
	}
}

class FWorldPlayCommand : public IAutomationLatentCommand
{
public:

	explicit FWorldPlayCommand(FAutomationTestBase* InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		PC = World ? Cast<ACombatPlayerController>(World->GetFirstPlayerController()) : nullptr;
		Player = PC ? PC->GetPawn<ACombatCharacter>() : nullptr;

		if (!Player)
		{
			if (GetCurrentRunTime() > 60.0)
			{
				Test->AddError(TEXT("hrac se do minuty neobjevil"));
				return true;
			}
			return false;
		}

		// skutecny cas, protoze menu hru zastavi
		const double Now = World->GetRealTimeSeconds();
		const double Age = Now - StepTime;
		UStatsComponent* Stats = Player->GetStats();

		switch (Step)
		{
		case 0: // smecky kolem startu existuji, zbytek mapy spi
			if (World->GetTimeSeconds() > 5.0)
			{
				const int32 Awake = Count<AMonster>(World);
				Test->AddInfo(FString::Printf(TEXT("na startu bdi %d monster, smecek na mape %d, kamenu %d"), Awake, Count<AMonsterPack>(World), Count<AMetinStone>(World)));
				Test->TestTrue(TEXT("pobliz startu jsou monstra"), Awake > 0);
				Test->TestTrue(TEXT("vzdalena monstra neexistuji"), Awake <= 24);

				// jmeno se orizne na 16 znaku a ulozi i s hacky; pak se vrati to, ktere si zvolil hrac
				const FString OldName = PC->GetCharacterName();
				PC->SetCharacterName(TEXT("  Žluťoučký Bojovník Tonda "));
				Test->TestEqual(TEXT("jmeno nad hlavou"), Stats->DisplayName.ToString(), FString(TEXT("Žluťoučký Bojovn")));
				Test->TestEqual(TEXT("ulozene jmeno"), PC->GetCharacterName(), FString(TEXT("Žluťoučký Bojovn")));
				PC->SetCharacterName(TEXT("   "));
				Test->TestTrue(TEXT("prazdne jmeno se neulozi"), PC->GetCharacterName().IsEmpty() && !Stats->DisplayName.IsEmpty());
				PC->SetCharacterName(OldName);

				// dohled a stiny jdou zmenit zvlast; pak se vrati to, co ma nastavene hrac
				UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings();
				const int32 OldDistance = Settings->GetViewDistanceQuality(), OldShadows = Settings->GetShadowQuality();
				const auto Setting = [](const TCHAR* Name) { return IConsoleManager::Get().FindConsoleVariable(Name)->GetFloat(); };
				SMetinMenu::ApplyViewDistance(2);
				const float Far = Setting(TEXT("r.ViewDistanceScale"));
				SMetinMenu::ApplyViewDistance(0);
				Test->TestTrue(TEXT("blizky dohled kresli nejvys polovinu"), Setting(TEXT("r.ViewDistanceScale")) <= Far * 0.5f);
				Test->TestEqual(TEXT("dohled nemeni stiny"), Settings->GetShadowQuality(), OldShadows);
				SMetinMenu::ApplyShadows(0);
				Test->TestEqual(TEXT("stiny jdou vypnout"), Setting(TEXT("r.ShadowQuality")), 0.0f);
				Settings->SetViewDistanceQuality(OldDistance);
				Settings->SetShadowQuality(OldShadows);
				Settings->ApplyNonResolutionSettings();
				Settings->SaveSettings();
				Shot(TEXT("svet_start"));
				Next(Now);
			}
			break;

		case 1: // smecka vznikne u hrace
			if (Age > 0.5)
			{
				DestroyAll<AMonsterPack>(World);
				DestroyAll<AMonster>(World);
				World->SpawnActor<AMonsterPack>(Player->GetActorLocation() + FVector(0.0f, 3000.0f, 0.0f), FRotator::ZeroRotator);
				Next(Now);
			}
			break;

		case 2:
			if (Age > 2.5)
			{
				Test->TestEqual(TEXT("smecka ma vsechny cleny"), Count<AMonster>(World), 4);
				Home = Player->GetActorLocation();
				Teleport(Player, Home + FVector(0.0f, 15000.0f, 0.0f), 90.0f);
				Next(Now);
			}
			break;

		case 3: // a zmizi, kdyz hrac odejde
			if (Age > 1.0)
			{
				Test->TestEqual(TEXT("opustena smecka zmizi"), Count<AMonster>(World), 0);
				DestroyAll<AMonsterPack>(World);
				Teleport(Player, Home, 90.0f);
				Wolf = AMonster::Spawn(World, FName("Wolf"), 1, Home + FVector(0.0f, 900.0f, 0.0f), true);
				Test->TestNotNull(TEXT("vlk vznikl"), Wolf.Get());
				Next(Now);
			}
			break;

		case 4: // vlk dobehne a kousne
			if (Stats->HP < Stats->MaxHP || Age > 8.0)
			{
				Test->TestTrue(TEXT("vlk hrace kousl"), Stats->HP < Stats->MaxHP);
				Shot(TEXT("svet_vlk"));
				OldXP = PC->XP;
				Next(Now);
			}
			break;

		case 5: // zabit ho mysi
			if (Wolf.IsValid() && !StatsOf(Wolf.Get())->IsDead())
			{
				const FVector To = Wolf->GetActorLocation() - Player->GetActorLocation();
				Player->SetActorRotation(FRotator(0.0f, To.Rotation().Yaw, 0.0f));
				if (!bHolding)
				{
					bHolding = true;
					Press(EKeys::LeftMouseButton, true);
				}
			}
			else if (Age > 0.4)
			{
				Press(EKeys::LeftMouseButton, false);
				Test->TestTrue(TEXT("za vlka jsou zkusenosti"), PC->XP > OldXP);
				DestroyAll<ALootPickup>(World);
				ALootPickup::Drop(World, ELootType::Yang, 50, NAME_None, Player->GetActorLocation());
				ALootPickup::Drop(World, ELootType::HealthPotion, 1, NAME_None, Player->GetActorLocation());
				ALootPickup::Drop(World, ELootType::ManaPotion, 1, NAME_None, Player->GetActorLocation());
				ALootPickup::Drop(World, ELootType::Weapon, 1, FName("Moon"), Player->GetActorLocation());
				OldPotions = PC->HealthPotions;
				OldYang = PC->Yang;
				Next(Now);
			}
			if (Age > 12.0)
			{
				Test->AddError(TEXT("vlka se nepodarilo zabit"));
				return true;
			}
			break;

		case 6:
			if (Age > 0.6 && !bShot)
			{
				bShot = true;
				Shot(TEXT("svet_loot"));
			}
			if (Age > 1.0)
			{
				Tap(EKeys::E);
				Next(Now);
			}
			break;

		case 7: // loot je v inventari, lektvar leci
			if (Age > 0.3)
			{
				Test->TestEqual(TEXT("Yang se pricetl"), PC->Yang, OldYang + 50);
				Test->TestEqual(TEXT("lektvar se pricetl"), PC->HealthPotions, OldPotions + 1);
				Test->TestTrue(TEXT("mec je v inventari"), PC->GetOwnedWeapons().Contains(FName("Moon")));
				Test->TestEqual(TEXT("na zemi nic nezbylo"), Count<ALootPickup>(World), 0);
				Stats->HP = 50.0f;
				Tap(EKeys::Q);
				Next(Now);
			}
			break;

		case 8:
			if (Age > 0.3)
			{
				Test->TestEqual(TEXT("lektvar vylecil 40 %"), Stats->HP, 50.0f + Stats->MaxHP * 0.4f);
				Test->TestEqual(TEXT("lektvar ubyl"), PC->HealthPotions, OldPotions);
				OldMaxHP = Stats->MaxHP;
				PC->XP = 0;
				PC->GainXP(230); // 100 + 125 = level 3 a 5 zkusenosti navic
				Test->TestEqual(TEXT("dva levely naraz"), PC->Level, 3);
				Test->TestEqual(TEXT("zbytek zkusenosti zustal"), PC->XP, 5);
				Test->TestEqual(TEXT("level prida zivot"), Stats->MaxHP, OldMaxHP + 50.0f);
				Test->TestEqual(TEXT("level doplni zivot"), Stats->HP, Stats->MaxHP);
				Next(Now);
			}
			break;

		case 9:
			if (Age > 0.35 && !bShot)
			{
				bShot = true;
				Shot(TEXT("svet_level"));
			}
			if (Age > 2.0) // skill 1 tak, jak ho posle ceska klavesnice: klavesa '1', znak '+'
			{
				OldMP = Stats->MP;
				FSlateApplication::Get().SetAllUserFocusToGameViewport();
				FSlateApplication::Get().OnKeyDown('1', '+', false);
				FSlateApplication::Get().OnKeyUp('1', '+', false);
				Next(Now);
			}
			break;

		case 10:
			if (Age > 0.3)
			{
				Test->TestTrue(TEXT("ceska klavesa + zapne auru"), Player->GetSkills()->GetDamageMultiplier() > 1.0f);
				Test->TestTrue(TEXT("aura stoji manu"), Stats->MP < OldMP);
				SpawnTargets(World);
				Tap(EKeys::Two);
				Next(Now);
			}
			break;

		case 11: // tocivy sek zasahne vsechny kolem dokola
			if (Age > 0.25 && !bShot)
			{
				bShot = true;
				Shot(TEXT("svet_skill2"));
			}
			if (Age > 0.9)
			{
				Test->TestEqual(TEXT("tocivy sek zasahl vsechny 4"), HurtTargets(), 4);
				DestroyAll<AMonster>(World);
				Home = Player->GetActorLocation();
				SpawnTargets(World);
				Tap(EKeys::Three);
				Next(Now);
			}
			break;

		case 12: // vypad
			if (Age > 0.12 && !bShot)
			{
				bShot = true;
				Shot(TEXT("svet_skill3"));
			}
			if (Age > 0.8)
			{
				const float Moved = FVector::Dist2D(Home, Player->GetActorLocation());
				Test->AddInfo(FString::Printf(TEXT("vypad: %.0f cm, zasazeno %d"), Moved, HurtTargets()));
				Test->TestTrue(TEXT("vypad popojede aspon 4 m"), Moved > 400.0f);
				Test->TestTrue(TEXT("vypad zasahne, co je v ceste"), HurtTargets() >= 1);
				DestroyAll<AMonster>(World);
				Stats->MP = Stats->MaxMP;
				SpawnTargets(World);
				Tap(EKeys::Four);
				Next(Now);
			}
			break;

		case 13: // uder do zeme
			if (Age > 0.62 && !bShot)
			{
				bShot = true;
				Shot(TEXT("svet_skill4"));
			}
			if (Age > 1.2)
			{
				Test->TestEqual(TEXT("uder do zeme zasahl vsechny 4"), HurtTargets(), 4);
				DestroyAll<AMonster>(World);
				Tap(EKeys::Two);
				Next(Now);
			}
			break;

		case 14: // odpocitavani plati; pri malem zivote a mane panel bubla, M otevre mapu
			if (Age > 0.3 && Clicks == 0)
			{
				++Clicks;
				Test->TestFalse(TEXT("skill v odpocitavani nejde pouzit"), Player->GetSkills()->IsBusy());
				Stats->HP = Stats->MaxHP * 0.18f;
				Stats->MP = Stats->MaxMP * 0.15f;
			}
			if (Age > 1.3 && !bShot)
			{
				bShot = true;
				Shot(TEXT("panel_malo"));
			}
			if (Age > 1.7 && Clicks == 1)
			{
				++Clicks;
				Tap(EKeys::M);
			}
			if (Age > 2.3 && Clicks == 2)
			{
				++Clicks;
				Test->TestTrue(TEXT("M otevre mapu"), IsMapOpen(World));
				Shot(TEXT("mapa"));
			}
			if (Age > 2.7 && Clicks == 3)
			{
				++Clicks;
				Tap(EKeys::M);
			}
			if (Age > 3.0)
			{
				Test->TestFalse(TEXT("dalsi M mapu zavre"), IsMapOpen(World));
				for (TActorIterator<AMetinStone> It(World); It; ++It)
				{
					if (!Stone.IsValid() || It->Level < Stone->Level)
					{
						Stone = *It;
					}
				}
				Teleport(Player, Stone->GetActorLocation() - FVector(0.0f, 350.0f, 0.0f), 90.0f);
				Stats->MaxHP = 5000.0f;
				Stats->Refill();
				Next(Now);
			}
			break;

		case 15: // kamen pod 60 % = dve vlny
			if (Age > 0.8)
			{
				DestroyAll<AMonster>(World);
				OldLevel = PC->Level;
				OldXP = PC->XP;
				UStatsComponent* StoneStats = StatsOf(Stone.Get());
				Stone->ApplyDamage(StoneStats->MaxHP * 0.45f + StoneStats->Defense, Player, Stone->GetActorLocation(), FVector::ZeroVector);
				PC->SetTarget(StoneStats);
				Test->TestEqual(TEXT("po 45 % prisly dve vlny"), Stone->GetWavesSpawned(), 2);
				Test->TestEqual(TEXT("vsechna monstra vln vznikla"), Count<AMonster>(World), 2 * Stone->WaveSize);
				Next(Now);
			}
			break;

		case 16:
			if (Age > 0.5 && !bShot)
			{
				bShot = true;
				Shot(TEXT("svet_kamen"));
			}
			if (Age > 1.5)
			{
				Stone->RespawnDelay = 1.0f;
				Stone->ApplyDamage(1000000.0f, Player, Stone->GetActorLocation(), FVector::ZeroVector);
				Test->TestTrue(TEXT("rozbity kamen zmizi"), Stone->IsHidden());
				Test->TestEqual(TEXT("celkem ctyri vlny"), Stone->GetWavesSpawned(), 4);
				Test->TestTrue(TEXT("kamen da zkusenosti"), PC->Level > OldLevel || PC->XP > OldXP);
				Test->TestTrue(TEXT("kamen vysype odmenu"), Count<ALootPickup>(World) >= 6);
				DestroyAll<AMonster>(World);
				Next(Now);
			}
			break;

		case 17: // menu zastavi hru a zase ji pusti
			if (Age > 1.0)
			{
				Tap(EKeys::Escape);
				Next(Now);
			}
			break;

		case 18:
			if (Age > 0.3 && !bShot)
			{
				bShot = true;
				Test->TestTrue(TEXT("menu zastavi hru"), World->IsPaused());
				Shot(TEXT("svet_menu"));
			}
			if (Age > 0.8)
			{
				Tap(EKeys::Escape);
				Next(Now);
			}
			break;

		case 19:
			if (Age > 0.3)
			{
				Test->TestFalse(TEXT("zavrene menu hru pusti"), World->IsPaused());
				// dal, nez kam monstra vidi
				Pack = World->SpawnActor<AMonsterPack>(Player->GetActorLocation() + FVector(0.0f, 2500.0f, 0.0f), FRotator::ZeroRotator);
				Pack->RespawnDelay = 1.0f;
				Next(Now);
			}
			break;

		case 20: // jeden zasah rozzuri celou smecku
			if (Age > 2.5)
			{
				TArray<AMonster*> Wolves = Living(World);
				Test->TestEqual(TEXT("smecka ma ctyri cleny"), Wolves.Num(), 4);
				Test->TestFalse(TEXT("smecka hrace jeste nevidi"), Wolves.ContainsByPredicate([](const AMonster* Member) { return Member->IsAngry(); }));
				if (Wolves.Num() > 0)
				{
					Wolves[0]->ApplyDamage(5.0f, Player, Wolves[0]->GetActorLocation(), FVector::ZeroVector);
				}
				for (AMonster* Member : Wolves)
				{
					Test->TestTrue(TEXT("zautoci cela smecka"), Member->IsAngry());
					Member->ApplyDamage(1000000.0f, Player, Member->GetActorLocation(), FVector::ZeroVector);
				}
				Test->TestEqual(TEXT("smecka je vybita"), Living(World).Num(), 0);
				Next(Now);
			}
			break;

		case 21: // vybita smecka i rozbity kamen se vrati
			if (Age > 4.0)
			{
				Test->TestEqual(TEXT("nova smecka"), Living(World).Num(), 4);
				Test->TestTrue(TEXT("kamen je zpatky a cely"), !Stone->IsHidden() && StatsOf(Stone.Get())->GetHPPercent() >= 1.0f);

				DestroyAll<AMonsterPack>(World);
				DestroyAll<AMonster>(World);
				DestroyAll<ALootPickup>(World);
				Smith = FindPerson(World, FName("Kovar"));
				if (!Test->TestNotNull(TEXT("ve vesnici je kovar"), Smith.Get()))
				{
					return true;
				}
				Teleport(Player, Smith->GetActorLocation() + Smith->GetActorForwardVector() * 220.0f, Smith->GetActorRotation().Yaw + 180.0f);
				PC->Level = 3;
				Player->SetLevel(3);
				PC->EquipWeapon(FName("Moon"));
				// bez ukolu otevre E rovnou kovarnu, ukoly zkousi World.Quests
				for (const TCHAR* Quest : { TEXT("Ocel"), TEXT("DenniUlomky"), TEXT("Golemi") })
				{
					PC->DoneQuests.Add(FName(Quest), static_cast<int32>(FDateTime::Now().GetTicks() / ETimespan::TicksPerDay));
				}
				for (const TCHAR* Piece : { TEXT("Radiant"), TEXT("Tiger"), TEXT("Dragon"), TEXT("DragonHelmet"), TEXT("DragonShield"), TEXT("DragonBoots") })
				{
					ALootPickup::Drop(World, ELootType::Armor, 1, FName(Piece), Player->GetActorLocation());
				}
				Next(Now);
			}
			break;

		case 22: // zbroj ze zeme, na nizkem levelu nejde obleci
			if (Age > 0.8 && !bShot)
			{
				bShot = true;
				Shot(TEXT("zbroj_loot"));
			}
			if (Age > 1.2)
			{
				Tap(EKeys::E);
				Next(Now);
			}
			break;

		case 23:
			if (Age > 0.3)
			{
				Test->TestEqual(TEXT("zbroj je v inventari"), PC->GetOwnedArmor().Num(), 7);
				Test->TestFalse(TEXT("sebrani loot neotevre kovare"), PC->IsSmithOpen());
				const float OldDefense = Stats->Defense;
				PC->WearArmor(FName("Dragon"));
				Test->TestFalse(TEXT("draci zbroj na levelu 3 nejde"), PC->IsWorn(FName("Dragon")));
				Test->TestEqual(TEXT("obrana se nezmenila"), Stats->Defense, OldDefense);

				PC->Level = 12;
				Player->SetLevel(12);
				OldMaxHP = Stats->MaxHP;
				const float Bare = Stats->Defense;
				for (const TCHAR* Piece : { TEXT("Dragon"), TEXT("DragonHelmet"), TEXT("DragonShield"), TEXT("DragonBoots") })
				{
					PC->WearArmor(FName(Piece));
				}
				Test->TestFalse(TEXT("stara zbroj se svlekla"), PC->IsWorn(FName("Knight")));
				Test->TestEqual(TEXT("obrana cele draci sady misto rytirske"), Stats->Defense, Bare - 1.0f + 7.0f + 3.0f + 4.0f + 2.0f);
				Test->TestEqual(TEXT("zbroj prida zivot"), Stats->MaxHP, OldMaxHP + 210.0f);
				Test->TestTrue(TEXT("postava vypada jinak"), Player->GetMesh()->GetSkeletalMeshAsset()->GetName().Contains(TEXT("Zbroj_Drak")));
				Test->TestNotNull(TEXT("animace jedou i po prevleceni"), Cast<UMetinAnim>(Player->GetMesh()->GetAnimInstance()));
				Test->TestTrue(TEXT("puvodni mec modelu je schovany"), Player->GetMesh()->IsBoneHiddenByName(FName("sword_bottom")));
				Tap(EKeys::I);
				PC->SetControlRotation(FRotator(-8.0f, Player->GetActorRotation().Yaw + 160.0f, 0.0f)); // na snimku zepredu
				Next(Now);
			}
			break;

		case 24:
			if (Age > 1.0 && !bShot)
			{
				bShot = true;
				Shot(TEXT("zbroj_inventar"));
			}
			// klik mysi na nasazenou helmu ji sunda, dalsi klik v mrizce zase nasadi
			if (Age > 1.2 && Clicks < 2 && Age > 1.2 + 0.4 * Clicks)
			{
				Test->TestEqual(TEXT("helma pred kliknutim"), PC->IsWorn(FName("DragonHelmet")), Clicks == 0);
				Click(FName("DragonHelmet"));
				++Clicks;
			}
			// tazeni: zbroj v mrizce jinam, helma z hlavy do mrizky a zase zpatky
			if (Age > 2.0 && Clicks == 2)
			{
				++Clicks;
				Test->TestTrue(TEXT("helma je klikanim zpatky na hlave"), PC->IsWorn(FName("DragonHelmet")));
				TestMouse::Drag(PC->GetInventoryPanel()->GetTileCenter(FName("Tiger")), PC->GetInventoryPanel()->GetCellCenter(4, 5));
			}
			if (Age > 2.4 && Clicks == 3)
			{
				++Clicks;
				Test->TestTrue(TEXT("tazena zbroj lezi, kam ji mys pustila"), PC->BagSpots.FindRef(FName("Tiger")) / 5 >= 4 && PC->BagSpots.FindRef(FName("Tiger")) % 5 == 4);
				HelmetPlace = PC->GetInventoryPanel()->GetTileCenter(FName("DragonHelmet"));
				TestMouse::Drag(HelmetPlace, PC->GetInventoryPanel()->GetCellCenter(3, 7));
			}
			if (Age > 2.8 && Clicks == 4)
			{
				++Clicks;
				Test->TestFalse(TEXT("helma odtazena do mrizky je dole"), PC->IsWorn(FName("DragonHelmet")));
				TestMouse::Drag(PC->GetInventoryPanel()->GetTileCenter(FName("DragonHelmet")), HelmetPlace);
			}
			if (Age > 3.2)
			{
				Test->TestTrue(TEXT("helma pretazena na postavu je na hlave"), PC->IsWorn(FName("DragonHelmet")));
				Tap(EKeys::E); // z inventare rovnou ke kovari
				Next(Now);
			}
			break;

		case 25: // kovar
			if (Age > 0.3 && Clicks == 0)
			{
				++Clicks;
				Test->TestTrue(TEXT("kovar se otevrel"), PC->IsSmithOpen());
				PC->Yang = 0;
				PC->UpgradeItem(FName("Dragon"));
				Test->TestEqual(TEXT("bez penez nic"), PC->GetUpgrade(FName("Dragon")), 0);
				PC->Yang = 100000;
				Click(FName("Dragon"));
				Test->TestEqual(TEXT("klik u kovare vec vybere"), PC->GetSmithItem(), FName("Dragon"));
				Test->TestEqual(TEXT("a jeste nic nestoji"), PC->Yang, 100000);
			}
			if (Age > 0.7)
			{
				const float OldDefense = Stats->Defense;
				const int32 Price = PC->GetUpgradePrice(FName("Dragon"));
				Click(FName("Upgrade"));
				Test->TestEqual(TEXT("prvni vylepseni vyjde vzdycky"), PC->GetUpgrade(FName("Dragon")), 1);
				Test->TestEqual(TEXT("vylepseni stoji Yangy"), PC->Yang, 100000 - Price);
				Test->TestEqual(TEXT("vylepsena zbroj chrani o desetinu vic"), Stats->Defense, OldDefense + 0.7f, 0.001f);

				// po mnoha pokusech stupen nikdy nevyleze z 0 az 9 a cena i sance sedi s nabidkou
				for (int32 Try = 0; Try < 300; ++Try)
				{
					PC->Yang = 100000;
					PC->UpgradeItem(FName("Novice"));
					const int32 Upgrade = PC->GetUpgrade(FName("Novice"));
					if (Upgrade < 0 || Upgrade > ACombatPlayerController::MaxUpgrade)
					{
						Test->AddError(TEXT("vylepseni mimo 0 az 9"));
						break;
					}
				}
				OldPotions = PC->HealthPotions;
				PC->Yang = 1000;
				PC->BuyPotion(true);
				Test->TestEqual(TEXT("koupeny lektvar"), PC->HealthPotions, OldPotions + 1);
				Test->TestEqual(TEXT("lektvar stoji Yangy"), PC->Yang, 1000 - ACombatPlayerController::PotionPrice);
				Next(Now);
			}
			break;

		case 26:
			if (Age > 0.6 && !bShot)
			{
				bShot = true;
				Shot(TEXT("kovar"));
			}
			if (Age > 1.0)
			{
				// ulozit, vsechno zmenit, nacist: musi se vratit presne to, co bylo
				const int32 Yang = PC->Yang, Potions = PC->HealthPotions;
				PC->SaveSlot = 4;
				Test->TestTrue(TEXT("postup se ulozil"), PC->SaveProgress());
				PC->UpgradeItem(FName("Dragon")); // z +1 je +2 nebo 0
				ForgetProgress();
				Test->TestTrue(TEXT("postup se nacetl"), PC->LoadProgress(4));
				Test->TestTrue(TEXT("nactene hodnoty sedi"), PC->Level == 12 && PC->Yang == Yang && PC->HealthPotions == Potions);
				Test->TestTrue(TEXT("nactene veci sedi"), PC->GetOwnedArmor().Num() == 7 && PC->IsWorn(FName("Dragon")) && PC->GetUpgrade(FName("Dragon")) == 1);

				// pul souboru, jako kdyz vypadne proud uprostred zapisu: nacte se zaloha; hlasku enginu da jen nektere misto rezu
				TArray<uint8> Bytes;
				UGameplayStatics::LoadDataFromSlot(Bytes, TEXT("Zkouska4"), 0);
				Bytes.SetNum(Bytes.Num() / 2);
				UGameplayStatics::SaveDataToSlot(Bytes, TEXT("Zkouska4"), 0);
				ForgetProgress();
				Test->AddExpectedError(TEXT("Failed loading tagged"), EAutomationExpectedErrorFlags::Contains, -1);
				Test->AddExpectedError(TEXT("je poskozena"), EAutomationExpectedErrorFlags::Contains, 1);
				Test->TestTrue(TEXT("poskozeny soubor nahradi zaloha"), PC->LoadProgress(4));
				Test->TestTrue(TEXT("hodnoty ze zalohy sedi"), PC->Level == 12 && PC->Yang == Yang && PC->GetOwnedArmor().Num() == 7);
				PC->DeleteCharacter(4);

				Teleport(Player, Home, 90.0f);
				Next(Now);
			}
			break;

		case 27: // zed mezi hracem a vlkem: musi ji obejit
			if (Age > 0.5)
			{
				Test->TestFalse(TEXT("odchodem se kovar zavre"), PC->IsSmithOpen());
				Wall = World->SpawnActorDeferred<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(FRotator::ZeroRotator, Player->GetActorLocation() + FVector(0.0f, 550.0f, 0.0f), FVector(8.0f, 0.5f, 6.0f)));
				Wall->SetMobility(EComponentMobility::Movable);
				Wall->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
				Wall->FinishSpawning(Wall->GetActorTransform());
				Wolf = AMonster::Spawn(World, FName("Wolf"), 1, Player->GetActorLocation() + FVector(0.0f, 1000.0f, 0.0f), true);
				Stats->Refill();
				Next(Now);
			}
			break;

		case 28:
			if (Age > 1.2 && !bShot)
			{
				bShot = true;
				Shot(TEXT("obchazeni"));
			}
			if (Stats->HP < Stats->MaxHP || Age > 10.0)
			{
				Test->TestTrue(TEXT("vlk obesel zed a kousl"), Stats->HP < Stats->MaxHP);
				Test->AddInfo(FString::Printf(TEXT("obejiti zdi: %.1f s"), Age));
				Wall->Destroy();
				Wolf->Destroy();
				return true;
			}
			break;
		}

		return false;
	}

private:

	void Next(double Now)
	{
		++Step;
		StepTime = Now;
		bShot = false;
		Clicks = 0;
	}

	void Press(const FKey& Key, bool bDown)
	{
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.0f : 0.0f));
	}

	/** Skutecny klik mysi na policko v inventari */
	void Click(FName Tile)
	{
		const FVector2D At = PC->GetInventoryPanel() ? PC->GetInventoryPanel()->GetTileCenter(Tile) : FVector2D::ZeroVector;
		if (!Test->TestTrue(Tile.ToString() + TEXT(" je v okne videt"), !At.IsZero()))
		{
			return;
		}
		ClickAt(At);
	}

	static void ClickAt(const FVector2D& At)
	{
		TestMouse::Left(At, true);
		TestMouse::Left(At, false);
	}

	void ForgetProgress()
	{
		PC->Level = 1;
		PC->Yang = PC->HealthPotions = 0;
		PC->WearArmor(FName("Knight"));
	}

	void Tap(const FKey& Key)
	{
		Press(Key, true);
		Press(Key, false);
	}

	static bool IsMapOpen(const UWorld* World)
	{
		for (TObjectIterator<UMetinHudWidget> It; It; ++It)
		{
			if (It->GetWorld() == World && It->IsMapOpen())
			{
				return true;
			}
		}
		return false;
	}

	static TArray<AMonster*> Living(UWorld* World)
	{
		TArray<AMonster*> Found;
		for (TActorIterator<AMonster> It(World); It; ++It)
		{
			if (!It->GetStats()->IsDead())
			{
				Found.Add(*It);
			}
		}
		return Found;
	}

	/** Ctyri omracena monstra kolem hrace */
	void SpawnTargets(UWorld* World)
	{
		Targets.Reset();
		for (int32 Index = 0; Index < 4; ++Index)
		{
			const FVector Offset = Player->GetActorForwardVector().RotateAngleAxis(90.0f * Index, FVector::UpVector) * 190.0f;
			AMonster* Monster = AMonster::Spawn(World, Index % 2 ? FName("Boar") : FName("Orc"), 8, Player->GetActorLocation() + Offset, true);
			if (Test->TestNotNull(TEXT("cil vznikl"), Monster))
			{
				Monster->Stun(20.0f);
				Targets.Add(Monster);
			}
		}
	}

	int32 HurtTargets() const
	{
		int32 Hurt = 0;
		for (const TWeakObjectPtr<AMonster>& Target : Targets)
		{
			Hurt += !Target.IsValid() || Target->GetStats()->GetHPPercent() < 1.0f;
		}
		return Hurt;
	}

	FAutomationTestBase* Test;
	ACombatPlayerController* PC = nullptr;
	ACombatCharacter* Player = nullptr;
	TWeakObjectPtr<AMonster> Wolf;
	TWeakObjectPtr<AMetinStone> Stone;
	TWeakObjectPtr<AMonsterPack> Pack;
	TWeakObjectPtr<ASmith> Smith;
	int32 Clicks = 0;
	FVector2D HelmetPlace = FVector2D::ZeroVector;
	TWeakObjectPtr<AStaticMeshActor> Wall;
	TArray<TWeakObjectPtr<AMonster>> Targets;
	FVector Home = FVector::ZeroVector;
	double StepTime = 0.0;
	int32 Step = 0;
	int32 OldXP = 0;
	int32 OldLevel = 0;
	int32 OldYang = 0;
	int32 OldPotions = 0;
	float OldMaxHP = 0.0f;
	float OldMP = 0.0f;
	bool bHolding = false;
	bool bShot = false;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWorldPlayTest, "Yamurath.World.Play", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FWorldPlayTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(WorldMap, true);
	ADD_LATENT_AUTOMATION_COMMAND(FWorldPlayCommand(this));
	return true;
}

/** U kazdeho kamene vyvola obrance a hlida, ze dobehnou, kousou, nejdou pozpatku a po smrti zustanou lezet */
class FStoneDefendersCommand : public IAutomationLatentCommand
{
public:

	explicit FStoneDefendersCommand(FAutomationTestBase* InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		ACombatPlayerController* PC = World ? Cast<ACombatPlayerController>(World->GetFirstPlayerController()) : nullptr;
		ACombatCharacter* Player = PC ? PC->GetPawn<ACombatCharacter>() : nullptr;
		if (!Player)
		{
			return GetCurrentRunTime() > 60.0;
		}

		const double Now = World->GetTimeSeconds();
		if (Stones.IsEmpty())
		{
			if (Now < 3.0)
			{
				return false;
			}
			DestroyAll<AMonsterPack>(World);
			for (TActorIterator<AMetinStone> It(World); It; ++It)
			{
				Stones.Add(*It);
			}
			Stones.Sort([](const AMetinStone& A, const AMetinStone& B) { return A.Level < B.Level; });
			// -Kamen=2 zkusi jen treti kamen
			FParse::Value(FCommandLine::Get(), TEXT("Kamen="), Index);
			bOnlyOne = Index > 0;
			Visit(World, Player);
		}

		AMetinStone* Stone = Stones[Index];
		const double Age = Now - StepTime;
		switch (Step)
		{
		case 0:
			if (Age > 0.8)
			{
				Stone->ApplyDamage(StatsOf(Stone)->MaxHP * 0.45f + StatsOf(Stone)->Defense, Player, Stone->GetActorLocation(), FVector::ZeroVector);
				for (TActorIterator<AMonster> It(World); It; ++It)
				{
					if (It->GetDistanceTo(Stone) < 1500.0f)
					{
						Guards.Add({ *It });
					}
				}
				OldHP = Player->GetStats()->HP;
				Next(Now);
			}
			break;

		case 1:
			for (FGuard& Guard : Guards)
			{
				const AMonster* Monster = Guard.Monster.Get();
				const FVector To = Player->GetActorLocation() - Monster->GetActorLocation();
				const float Distance = To.Size2D();
				if (Distance < 300.0f && Guard.Arrived < 0.0f)
				{
					Guard.Arrived = Age;
				}
				Guard.Nearest = FMath::Min(Guard.Nearest, Distance);
				Guard.Last = Distance;
				Guard.Backwards += (Monster->GetVelocity() | Monster->GetActorForwardVector()) < -40.0 ? World->GetDeltaSeconds() : 0.0f;
				Falling += Monster->GetCharacterMovement()->IsFalling() && Age > 1.5 ? World->GetDeltaSeconds() : 0.0f;
				// doma v dosahu uz se jen toci, pocita se beh k hraci
				Guard.Away += Distance > 350.0f && (Monster->GetVelocity().GetSafeNormal2D() | To.GetSafeNormal2D()) < -0.3 ? World->GetDeltaSeconds() : 0.0f;
			}
			if (Age > 4.0 && !bShot)
			{
				bShot = true;
				Shot(FString::Printf(TEXT("kamen%d"), Index));
			}
			if (Age > 6.0)
			{
				int32 Arrived = 0;
				for (const FGuard& Guard : Guards)
				{
					// velka smecka se kolem hrace cela nevejde, druha rada ceka hned za prvni
					Arrived += Guard.Last < 600.0f;
					Test->AddInfo(FString::Printf(TEXT("%s: %s dobehl %.1f s, nejbliz %.0f, nakonec %.0f cm, pozpatku %.2f s, pryc %.2f s"), *Stone->StoneName.ToString(), *Guard.Monster->GetStats()->DisplayName.ToString(),
						Guard.Arrived, Guard.Nearest, Guard.Last, Guard.Backwards, Guard.Away));
					Test->TestTrue(TEXT("obrance nejde pozpatku"), Guard.Backwards < 0.25f);
				}
				Test->TestEqual(Stone->StoneName.ToString() + TEXT(": dobehli vsichni obranci"), Arrived, Guards.Num());
				Test->TestTrue(FString::Printf(TEXT("obranci stoji na zemi (ve vzduchu %.1f s)"), Falling), Falling < 0.5f);
				Test->TestTrue(Stone->StoneName.ToString() + TEXT(": obranci kousou"), Player->GetStats()->HP < OldHP - Stone->Level);
				for (const FGuard& Guard : Guards)
				{
					Guard.Monster->ApplyDamage(1000000.0f, Player, Guard.Monster->GetActorLocation(), FVector::ZeroVector);
				}
				Next(Now);
			}
			break;

		case 2: // mrtvy se nesmi zvednout, dokud nezmizi
			if (Age > 0.4)
			{
				for (const FGuard& Guard : Guards)
				{
					if (Guard.Monster.IsValid() && Guard.Monster->WasRecentlyRendered(0.1f))
					{
						Lying = FMath::Min(Lying, Guard.Monster->GetMesh()->GetAnimInstance()->GetSlotMontageGlobalWeight(UMetinAnim::Slot));
					}
				}
			}
			if (Age > 2.6 && !bShot)
			{
				bShot = true;
				Shot(FString::Printf(TEXT("mrtvi%d"), Index));
			}
			if (Age > 3.2)
			{
				Test->TestTrue(FString::Printf(TEXT("mrtvi lezi (%.2f)"), Lying), Lying > 0.95f);
				if (++Index >= Stones.Num() || bOnlyOne)
				{
					return true;
				}
				Visit(World, Player);
			}
			break;
		}
		return false;
	}

private:

	struct FGuard
	{
		TWeakObjectPtr<AMonster> Monster;
		float Arrived = -1.0f;
		float Nearest = 100000.0f;
		float Last = 0.0f;
		float Backwards = 0.0f;
		float Away = 0.0f;
	};

	void Next(double Now)
	{
		++Step;
		StepTime = Now;
		bShot = false;
	}

	/** Postavi hrace ke kameni, pokazde z jine strany */
	void Visit(UWorld* World, ACombatCharacter* Player)
	{
		DestroyAll<ALootPickup>(World);
		// u kazdeho kamene znovu: novy level vrati hraci obycejny zivot, umrel by a obranci by odesli domu
		Player->GetStats()->MaxHP = 1000000.0f;
		Player->GetStats()->Refill();
		Guards.Reset();
		Lying = 1.0f;
		Falling = 0.0f;
		const float Side = 90.0f * Index + 45.0f;
		Teleport(Player, Stones[Index]->GetActorLocation() - FRotator(0.0f, Side, 0.0f).Vector() * 260.0f, Side);
		Step = -1;
		Next(World->GetTimeSeconds());
	}

	FAutomationTestBase* Test;
	TArray<AMetinStone*> Stones;
	TArray<FGuard> Guards;
	double StepTime = 0.0;
	float OldHP = 0.0f;
	float Lying = 1.0f;
	float Falling = 0.0f;
	bool bOnlyOne = false;
	int32 Index = 0;
	int32 Step = 0;
	bool bShot = false;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FStoneDefendersTest, "Yamurath.World.Stones", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FStoneDefendersTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(WorldMap, true);
	ADD_LATENT_AUTOMATION_COMMAND(FStoneDefendersCommand(this));
	return true;
}

/** Projde zajimava mista, vyfoti je a u kazdeho zmeri snimky */
class FWorldTourCommand : public IAutomationLatentCommand
{
public:

	explicit FWorldTourCommand(FAutomationTestBase* InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		ACombatPlayerController* PC = World ? Cast<ACombatPlayerController>(World->GetFirstPlayerController()) : nullptr;
		ACombatCharacter* Player = PC ? PC->GetPawn<ACombatCharacter>() : nullptr;

		if (!Player)
		{
			return GetCurrentRunTime() > 60.0;
		}

		if (Stops.IsEmpty())
		{
			// monstra nesmi hrace zabit uprostred prohlidky
			Player->GetStats()->MaxHP = 1000000.0f;
			Player->GetStats()->Refill();

			Stops.Add({ TEXT("vesnice"), Player->GetActorLocation(), 90.0f });

			// volna kamera: odkud a kam se diva, metry na mape, vyska je nad zemi
			const struct { const TCHAR* Name; FVector From; FVector To; } Views[] = {
				{ TEXT("pohled_vesnice"), FVector(3, -208, 4.5), FVector(-3, -165, 5) },
				{ TEXT("pohled_svatyne"), FVector(6, -193, 2.2), FVector(25, -198, 4) },
				{ TEXT("pohled_pagoda"), FVector(-3, -192, 2), FVector(-24, -156, 11) },
				{ TEXT("pohled_torii"), FVector(1.5, -187, 1.8), FVector(9, -160, 3) },
				{ TEXT("pohled_hostinec"), FVector(-8, -195, 2.2), FVector(-25, -207, 4) },
				{ TEXT("pohled_jezirko"), FVector(-12, -203, 1.8), FVector(-22, -160, 7) },
				{ TEXT("pohled_tabor"), FVector(10, 146, 4), FVector(10, 185, 2) },
				{ TEXT("pohled_hrad"), FVector(74, -66, 5), FVector(150, -30, 18) },
				{ TEXT("pohled_hrad_schody"), FVector(47, -83, 2.2), FVector(111, -50, 6) },
				{ TEXT("pohled_hrad_nadvori"), FVector(108, -51.5, 2.5), FVector(150, -30, 12) },
				{ TEXT("pohled_hrad_shora"), FVector(82, -112, 70), FVector(145, -33, 12) },
				{ TEXT("pohled_hrad_boky"), FVector(168, -95, 45), FVector(150, -30, 10) },
				{ TEXT("pohled_hrad_zed"), FVector(131, -52, 2.2), FVector(146, -34, 7) },
				{ TEXT("pohled_hrad_vez"), FVector(141, -51, 1.8), FVector(154, -45, 2.2) },
				{ TEXT("pohled_hrad_zvenku"), FVector(176, -42, 6), FVector(154, -44, 2.5) },
				{ TEXT("pohled_hrad_sloup"), FVector(80.2, -73.6, 2.2), FVector(81.5, -65.1, 1.5) },
				{ TEXT("pohled_hrad_vrchol"), FVector(106.9, -59.9, 2.2), FVector(110.8, -50.1, 1.5) },
				{ TEXT("pohled_pagoda_pata"), FVector(-15.5, -165, 1.8), FVector(-24, -156, 1) },
				{ TEXT("pohled_pagoda_zadek"), FVector(-34, -148, 2), FVector(-24, -156, 1) },
				{ TEXT("pohled_svatyne_zblizka"), FVector(17.6, -197.4, 1.8), FVector(25, -198, 3.4) },
				{ TEXT("pohled_shora"), FVector(45, -243, 38), FVector(-5, -170, 0) },
				{ TEXT("pohled_metin"), FVector(-58, -138, 2.5), FVector(-66, -132, 2) },
				{ TEXT("pohled_zbroje"), FVector(0, -198.6, 1.5), FVector(0, -194, 0.95) },
				{ TEXT("pohled_kovar"), FVector(6.1, -192.1, 1.9), FVector(9.5, -187.5, 1.4) },
				{ TEXT("pohled_kovar_zblizka"), FVector(7.3, -189.2, 1.8), FVector(9.3, -187.9, 1.2) },
				{ TEXT("pohled_borovice"), FVector(-82, -66, 2.2), FVector(-91, -57, 7) },
				{ TEXT("pohled_les"), FVector(20, -40, 2.2), FVector(-10, 20, 6) },
				{ TEXT("bambus_stezka"), FVector(54, -203.6, 1.8), FVector(70, -198, 2.6) },
				{ TEXT("bambus_mytina"), FVector(70.5, -199.5, 1.9), FVector(84, -195.5, 2.4) },
				{ TEXT("bambus_shora"), FVector(40, -226, 24), FVector(84, -194, 2) },
				{ TEXT("bambus_mnich"), FVector(76.2, -192.2, 1.7), FVector(82, -193.6, 1.3) },
				{ TEXT("nove_osada"), FVector(-196, -178, 4), FVector(-228, -196, 1) },
				{ TEXT("nove_molo"), FVector(-237, -190, 2.5), FVector(-254, -201, 0.5) },
				{ TEXT("nove_vodopad"), FVector(-338, -183, 3), FVector(-356, -190, 9) },
				{ TEXT("nove_potok"), FVector(-315, -186, 5), FVector(-352, -193, 3) },
				{ TEXT("nove_bazina"), FVector(200, -190, 7), FVector(255, -220, 0) },
				{ TEXT("nove_vuz"), FVector(206, -193, 2), FVector(214, -200, 0.6) },
				{ TEXT("nove_udoli"), FVector(-236, 60, 3.5), FVector(-285, 74, 0) },
				{ TEXT("nove_souteska"), FVector(232, 95, 3), FVector(290, 100, 5) },
				{ TEXT("nove_lava"), FVector(218, 244, 7), FVector(255, 292, 0) },
				{ TEXT("nove_lava_zblizka"), FVector(240, 293, 2.2), FVector(230, 302, 0) },
				{ TEXT("nove_brany"), FVector(-59, 188, 1.8), FVector(-61, 250, 2) },
				{ TEXT("nove_chram"), FVector(-62, 292, 3), FVector(-62, 318, 4) } };
			// vsechny zbroje vedle sebe; vyhlazeny pohyb je v testu hrace, tady jde o vzhled
			float Side = 3.2f;
			PC->GetArmorTable()->ForeachRow<FArmorRow>(TEXT("Tour"), [this, World, &Side](const FName& RowName, const FArmorRow& Row)
			{
				if (USkeletalMesh* Look = Row.Mesh.LoadSynchronous())
				{
					ASkeletalMeshActor* Model = World->SpawnActor<ASkeletalMeshActor>(OnGround(World, FVector(Side, -194.0, 0.0)), FRotator(0.0f, 180.0f, 0.0f));
					Model->GetSkeletalMeshComponent()->SetSkeletalMesh(Look);
					Model->GetSkeletalMeshComponent()->bCastInsetShadow = true;
					Model->GetSkeletalMeshComponent()->MarkRenderStateDirty();
					Model->GetSkeletalMeshComponent()->PlayAnimation(LoadObject<UAnimSequence>(nullptr, TEXT("/Game/ParagonGreystone/Characters/Heroes/Greystone/Animations/Idle.Idle")), true);
					const FVector From = OnGround(World, FVector(Side + 0.9, -196.7, 1.5));
					Stops.Add({ TEXT("zbroj_") + RowName.ToString(), From, 0.0f, true, (OnGround(World, FVector(Side, -194.0, 1.05)) - From).Rotation() });
					Side -= 1.6f;
				}
			});
			for (const auto& View : Views)
			{
				const FVector From = OnGround(World, View.From);
				Stops.Add({ View.Name, From, 0.0f, true, (OnGround(World, View.To) - From).Rotation() });
			}
			for (TActorIterator<AMonsterPack> It(World); It; ++It)
			{
				if (!Stops.ContainsByPredicate([&It](const FStop& Stop) { return Stop.Name == It->Monster.ToString(); }))
				{
					Stops.Add({ It->Monster.ToString(), It->GetActorLocation() - FVector(0.0f, 1100.0f, 0.0f), 90.0f });
				}
			}
			// -Pohledy=nove_+pohled_pagoda projde jen zastavky s nekterym z techto zacatku
			if (FString Only; FParse::Value(FCommandLine::Get(), TEXT("Pohledy="), Only))
			{
				TArray<FString> Starts;
				Only.ParseIntoArray(Starts, TEXT("+"));
				Stops.RemoveAll([&Starts](const FStop& Stop) { return !Starts.ContainsByPredicate([&Stop](const FString& Name) { return Stop.Name.StartsWith(Name); }); });
			}
			Start = FPlatformTime::Seconds() + 6.0;
			return false;
		}

		const double Age = FPlatformTime::Seconds() - Start;
		if (Age < 0.0)
		{
			return false;
		}

		if (Index < 0 || Age > 4.0)
		{
			if (Index >= 0)
			{
				Test->AddInfo(FString::Printf(TEXT("VYKON %s: %.0f FPS, karta %.1f ms, monster %d"), *Stops[Index].Name, Frames / 1.2, Card / FMath::Max(1, Frames), Count<AMonster>(World)));
			}
			if (++Index >= Stops.Num())
			{
				return true;
			}
			if (Stops[Index].bCamera)
			{
				// hrac jde s kamerou, aby se nacetly spravne textury, ale stoji mimo zaber
				Teleport(Player, Stops[Index].Place - Stops[Index].View.Vector().GetSafeNormal2D() * 300.0f, Stops[Index].View.Yaw);
				Camera = Camera ? Camera : World->SpawnActor<ACameraActor>();
				Camera->GetCameraComponent()->bConstrainAspectRatio = false;
				Camera->SetActorLocationAndRotation(Stops[Index].Place, Stops[Index].View);
				PC->SetViewTarget(Camera);
			}
			else
			{
				PC->SetViewTarget(Player);
				Teleport(Player, Stops[Index].Place, Stops[Index].Yaw);
			}
			Start = FPlatformTime::Seconds();
			Frames = 0;
			Card = 0.0;
			bShot = bSecond = false;
			return false;
		}

		if (Age > 2.4 && !bShot)
		{
			bShot = true;
			Shot(TEXT("misto_") + Stops[Index].Name);
		}
		// druhy snimek o chvili pozdeji ukaze, co se hybe ve vetru
		if (Age > 3.8 && !bSecond && FParse::Param(FCommandLine::Get(), TEXT("vitr")))
		{
			bSecond = true;
			Shot(TEXT("misto_") + Stops[Index].Name + TEXT("_b"));
		}
		if (Age > 2.6 && Age <= 3.8)
		{
			Card += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
			++Frames;
		}
		return false;
	}

private:

	struct FStop
	{
		FString Name;
		FVector Place;
		float Yaw = 0.0f;
		bool bCamera = false;
		FRotator View = FRotator::ZeroRotator;
	};

	ACameraActor* Camera = nullptr;

	FAutomationTestBase* Test;
	TArray<FStop> Stops;
	double Start = 0.0;
	int32 Index = -1;
	int32 Frames = 0;
	double Card = 0.0;
	bool bShot = false;
	bool bSecond = false;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWorldTourTest, "Yamurath.World.Tour", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FWorldTourTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(WorldMap, true);
	if (FParse::Param(FCommandLine::Get(), TEXT("ultra")))
	{
		Scalability::FQualityLevels Ultra;
		Ultra.SetFromSingleQualityLevel(4);
		Scalability::SetQualityLevels(Ultra);
	}
	// -Kvalita=0 az 4 vyfoti vsechna mista v kvalite z menu
	if (int32 Quality = 0; FParse::Value(FCommandLine::Get(), TEXT("Kvalita="), Quality))
	{
		SMetinMenu::ApplyQuality(Quality);
	}
	// focenim se karta nema topit; nastaveni kvality limit prepise, proto az tady
	GEngine->SetMaxFPS(30.0f);
	ADD_LATENT_AUTOMATION_COMMAND(FWorldTourCommand(this));
	return true;
}


/** Na cem se da stat kus pred postavou: i molo, ne jen teren pod nim */
static bool FindFloor(const ASmith* Person, float Ahead, FHitResult& Hit)
{
	const FVector Spot = Person->GetActorLocation() + Person->GetActorForwardVector() * Ahead;
	return Person->GetWorld()->LineTraceSingleByObjectType(Hit, Spot, Spot - FVector(0, 0, 240), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(NAME_None, false, Person));
}

/** Pred postavu, a kdyz tam neni kam slapnout (rybar na konci mola), tak za ni */
static void Meet(ACombatCharacter* Player, const ASmith* Person, float Distance)
{
	FHitResult Floor;
	float Yaw = Person->GetActorRotation().Yaw + 180.0f;
	if (!FindFloor(Person, Distance, Floor) && FindFloor(Person, -Distance, Floor))
	{
		Yaw += 180.0f;
	}
	Player->TeleportTo(Floor.ImpactPoint + FVector(0.0f, 0.0f, 95.0f), FRotator(0.0f, Yaw, 0.0f), false, true);
	Player->GetController()->SetControlRotation(FRotator(-8.0f, Yaw - 25.0f, 0.0f));
}

/** Ukoly: prvni od starosty rozhovorem a mysi, pak cely pribeh az do konce a nakonec prohlidka vsech postav */
class FWorldQuestsCommand : public IAutomationLatentCommand
{
public:

	explicit FWorldQuestsCommand(FAutomationTestBase* InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		ACombatPlayerController* PC = World ? Cast<ACombatPlayerController>(World->GetFirstPlayerController()) : nullptr;
		ACombatCharacter* Player = PC ? PC->GetPawn<ACombatCharacter>() : nullptr;
		if (!Player)
		{
			return GetCurrentRunTime() > 60.0;
		}
		const double Now = World->GetTimeSeconds();
		if (Now < 3.0)
		{
			return false;
		}
		const double Age = Now - StepTime;
		const FName First("Vlci");
		switch (Step)
		{
		case 0: // kazdy ukol ma ve svete sve postavy
			DestroyAll<AMonsterPack>(World);
			DestroyAll<AMonster>(World);
			if (!Test->TestNotNull(TEXT("tabulka ukolu"), PC->GetQuestTable()) || !Test->TestNotNull(TEXT("starosta"), FindPerson(World, FName("Starosta"))))
			{
				return true;
			}
			PC->GetQuestTable()->ForeachRow<FQuestRow>(TEXT("Test"), [this, World](const FName& Quest, const FQuestRow& Row)
			{
				Quests.Add(Quest);
				for (const FName& Id : { Row.Giver, Row.Receiver })
				{
					Test->TestTrue(FString::Printf(TEXT("ukol %s: postava %s je ve svete"), *Quest.ToString(), *Id.ToString()), Id.IsNone() || FindPerson(World, Id));
				}
			});
			for (TActorIterator<ASmith> It(World); It; ++It)
			{
				People.Add(*It);
			}
			Test->TestEqual(TEXT("bez splneneho predchoziho je dalsi ukol zamceny"), PC->GetQuestState(FName("Kenta")), EQuestState::Locked);
			Meet(Player, FindPerson(World, FName("Starosta")), 220.0f);
			Next(Now);
			break;

		case 1: // prijmout mysi
		case 3: // odevzdat mysi
			if (Age > 0.8 && !bDone)
			{
				bDone = true;
				PC->CloseTalk();
				// E napred sbira korist, az pak mluvi
				DestroyAll<ALootPickup>(World);
				Tap(PC, EKeys::E);
			}
			if (Age > 1.5)
			{
				if (!Test->TestTrue(TEXT("E otevre rozhovor"), PC->GetTalkPanel().IsValid()))
				{
					return true;
				}
				Test->TestTrue(TEXT("jmenovka hrdiny v rozhovoru neni videt"), PC->GetPawn()->FindComponentByClass<UWidgetComponent>()->GetUserWidgetObject()->GetRenderOpacity() == 0.0f);
				Shot(Step == 1 ? TEXT("rozhovor_nabidka") : TEXT("rozhovor_hotovo"));
				Next(Now);
				Waiting = 0.4;
			}
			break;

		case 2:
			if (Age > Waiting && !bDone)
			{
				bDone = true;
				Click(PC);
				Test->TestEqual(TEXT("klik ukol prijme"), PC->GetQuestState(First), EQuestState::Active);
				// opravdova smrt vlku, ne jen zprava o ni
				for (int32 Number = 0; Number < 6; ++Number)
				{
					AMonster* Wolf = AMonster::Spawn(World, FName("Wolf"), 1, Player->GetActorLocation() + FRotator(0.0f, 60.0f * Number, 0.0f).Vector() * 500.0f, false);
					Wolf->ApplyDamage(10000.0f, Player, Wolf->GetActorLocation(), FVector::ZeroVector);
				}
				Test->TestEqual(TEXT("sest vlku ukol splni"), PC->GetQuestState(First), EQuestState::Ready);
				OldYang = PC->Yang;
			}
			if (Age > 1.2)
			{
				Shot(TEXT("ukol_splnen"));
				Next(Now);
			}
			break;

		case 4:
			if (Age > Waiting)
			{
				Click(PC);
				Test->TestEqual(TEXT("klik ukol odevzda"), PC->GetQuestState(First), EQuestState::Done);
				Test->TestTrue(TEXT("odmena v Yangu"), PC->Yang >= OldYang + PC->FindQuest(First)->Yang);
				Test->TestEqual(TEXT("dalsi ukol se nabidne"), PC->GetQuestState(FName("Kenta")), EQuestState::Offered);
				PC->CloseTalk();
				PC->AcceptQuest(FName("Kenta"));
				Tap(PC, EKeys::J);
				Next(Now);
			}
			break;

		case 5: // denik
			if (Age > 0.6)
			{
				Test->TestTrue(TEXT("J otevre denik"), PC->GetTalkPanel().IsValid() && !PC->GetTalkPanel()->GetPerson());
				Shot(TEXT("denik"));
				Next(Now);
			}
			break;

		case 6:
			if (Age > 0.3 && !bDone)
			{
				bDone = true;
				Tap(PC, EKeys::J);
			}
			if (Age > 0.6)
			{
				Test->TestFalse(TEXT("J denik zavre"), PC->GetTalkPanel().IsValid());
				Test->TestTrue(TEXT("jmenovka hrdiny je po rozhovoru zpatky"), PC->GetPawn()->FindComponentByClass<UWidgetComponent>()->GetUserWidgetObject()->GetRenderOpacity() == 1.0f);
				PC->Level = 30;
				Player->SetLevel(30);
				Next(Now);
			}
			break;

		case 7: // cely pribeh: kazdy ukol jde prijmout, splnit a odevzdat
			if (Current.IsNone())
			{
				const FName* Open = Quests.FindByPredicate([PC](const FName& Quest)
				{
					const EQuestState State = PC->GetQuestState(Quest);
					return State != EQuestState::Locked && State != EQuestState::Done;
				});
				if (!Open)
				{
					Test->TestEqual(TEXT("pribeh dojde az do konce"), PC->DoneQuests.Num(), Quests.Num());
					Next(Now);
					break;
				}
				Current = *Open;
				PC->AcceptQuest(Current);
				const FQuestRow* Row = PC->FindQuest(Current);
				if (Row->Kind == EQuestKind::Visit)
				{
					Teleport(Player, FVector(Row->Place.X, Row->Place.Y, 0.0), 0.0f);
				}
				else
				{
					for (int32 Number = 0; Number < Row->Count; ++Number)
					{
						PC->QuestEvent(Row->Kind, Row->Targets.IsEmpty() ? FName("Cokoliv") : Row->Targets[Number % Row->Targets.Num()]);
					}
				}
				StepTime = Now;
			}
			else if (PC->GetQuestState(Current) == EQuestState::Ready || Age > 3.0)
			{
				Test->TestEqual(FString::Printf(TEXT("ukol %s jde splnit"), *Current.ToString()), PC->GetQuestState(Current), EQuestState::Ready);
				PC->FinishQuest(Current);
				if (!Test->TestEqual(FString::Printf(TEXT("ukol %s jde odevzdat"), *Current.ToString()), PC->GetQuestState(Current), EQuestState::Done))
				{
					return true;
				}
				Current = NAME_None;
			}
			break;

		case 8: // prohlidka postav
			if (Index >= People.Num())
			{
				return true;
			}
			if (!bDone)
			{
				bDone = true;
				Meet(Player, People[Index], 260.0f);
				const float Sole = People[Index]->GetActorLocation().Z - People[Index]->Capsule->GetScaledCapsuleHalfHeight();
				// staci jedna strana: pred kovarem je kovadlina, pred rybarem voda
				double Gap = 1000.0;
				for (const float Ahead : { 60.0f, -60.0f })
				{
					FHitResult Floor;
					if (FindFloor(People[Index], Ahead, Floor) && FMath::Abs(Sole - Floor.ImpactPoint.Z) < FMath::Abs(Gap))
					{
						Gap = Sole - Floor.ImpactPoint.Z;
					}
				}
				Test->TestTrue(FString::Printf(TEXT("%s stoji na zemi (%.0f cm)"), *People[Index]->Title.ToString(), Gap), FMath::Abs(Gap) < 25.0);
				// hladina pod brehem nesmi byt zem, spadla by na ni korist; pod rybarem je dno jezera
				Test->TestTrue(TEXT("korist u postavy nespadne pod zem"), People[Index]->Id == FName("Rybar") || FMath::Abs(AMonster::FindGround(World, People[Index]->GetActorLocation()).Z - Sole) < 25.0f);
				Test->TestTrue(TEXT("a ma telo i pohyb"), People[Index]->Mesh->GetSkeletalMeshAsset() && People[Index]->Idle);
			}
			if (Age > 1.6)
			{
				Shot(FString::Printf(TEXT("postava_%s"), *People[Index]->Id.ToString()));
				++Index;
				StepTime = Now;
				bDone = false;
			}
			break;
		}
		return false;
	}

private:

	static void Tap(APlayerController* PC, const FKey& Key)
	{
		for (const EInputEvent Event : { IE_Pressed, IE_Released })
		{
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, Event, Event == IE_Pressed ? 1.0f : 0.0f));
		}
	}

	static void Click(ACombatPlayerController* PC)
	{
		if (PC->GetTalkPanel())
		{
			const FVector2D Button = PC->GetTalkPanel()->GetButtonCenter();
			TestMouse::Left(Button, true);
			TestMouse::Left(Button, false);
		}
	}

	void Next(double Now)
	{
		++Step;
		StepTime = Now;
		bDone = false;
	}

	FAutomationTestBase* Test;
	TArray<FName> Quests;
	TArray<ASmith*> People;
	FName Current;
	double StepTime = 0.0;
	double Waiting = 0.0;
	int32 Step = 0;
	int32 Index = 0;
	int32 OldYang = 0;
	bool bDone = false;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWorldQuestsTest, "Yamurath.World.Quests", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FWorldQuestsTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(WorldMap, true);
	ADD_LATENT_AUTOMATION_COMMAND(FWorldQuestsCommand(this));
	return true;
}

/** Rozhovor zblizka: kazda postava ma vsechny vety namluvene, pri reci hybe usty, kamera jde na jeji tvar a zase zpatky */
class FWorldFacesCommand : public IAutomationLatentCommand
{
public:

	explicit FWorldFacesCommand(FAutomationTestBase* InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		ACombatPlayerController* PC = World ? Cast<ACombatPlayerController>(World->GetFirstPlayerController()) : nullptr;
		ACombatCharacter* Player = PC ? PC->GetPawn<ACombatCharacter>() : nullptr;
		if (!Player)
		{
			return GetCurrentRunTime() > 60.0;
		}
		const double Now = World->GetTimeSeconds();
		if (Now < 3.0)
		{
			return false;
		}
		if (People.IsEmpty())
		{
			DestroyAll<AMonsterPack>(World);
			DestroyAll<AMonster>(World);
			for (TActorIterator<ASmith> It(World); It; ++It)
			{
				People.Add(*It);
				CheckVoice(World, It->Id.ToString() + TEXT("_Pozdrav"));
			}
			Test->TestEqual(TEXT("postav"), People.Num(), 11);
			PC->GetQuestTable()->ForeachRow<FQuestRow>(TEXT("Test"), [this, World](const FName& Quest, const FQuestRow& Row)
			{
				for (const TCHAR* Part : { TEXT("_Nabidka"), TEXT("_Cekani"), TEXT("_Dik") })
				{
					CheckVoice(World, Quest.ToString() + Part);
				}
			});
		}
		if (Index >= People.Num())
		{
			if (FParse::Param(FCommandLine::Get(), TEXT("textury")))
			{
				GEngine->Exec(World, TEXT("ListTextures"));
			}
			return true;
		}

		ASmith* Person = People[Index];
		const double Age = Now - StepTime;
		switch (Step)
		{
		case 0:
			Meet(Player, Person, 230.0f);
			Next(Now);
			break;

		case 1:
			if (Age > 1.2)
			{
				PC->OpenTalk(Person);
				Widest = 0.0f;
				Next(Now);
			}
			break;

		case 2:
			Widest = FMath::Max(Widest, Person->GetMouth());
			if (Age > 1.5 && (Person->GetMouth() > 0.6f || Age > 5.0))
			{
				Test->TestTrue(FString::Printf(TEXT("%s: kamera je na tvari"), *Person->Id.ToString()), PC->GetViewTarget() == Person);
				Test->TestTrue(FString::Printf(TEXT("%s pri reci hybe usty (%.2f)"), *Person->Id.ToString(), Widest), Widest > 0.3f);
				Shot(FString::Printf(TEXT("tvar_%s"), *Person->Id.ToString()));
				Next(Now);
			}
			break;

		case 3:
			if (Age > 0.3)
			{
				PC->CloseTalk();
				Next(Now);
			}
			break;

		case 4:
			if (Age > 0.7)
			{
				Test->TestTrue(TEXT("po rozhovoru je kamera zpatky za hrdinou"), PC->GetViewTarget() == Player && PC->HiddenActors.IsEmpty());
				Test->TestTrue(FString::Printf(TEXT("%s po zavreni okna zmlkne (%.2f)"), *Person->Id.ToString(), Person->GetMouth()), Person->GetMouth() < 0.05f);
				++Index;
				Step = 0;
			}
			break;
		}
		return false;
	}

private:

	void CheckVoice(UWorld* World, const FString& Line)
	{
		const UDataTable* Table = World->GetAuthGameMode<ACombatGameMode>()->VoiceTable;
		const FVoiceRow* Row = Table ? Table->FindRow<FVoiceRow>(FName(*Line), TEXT("Test"), false) : nullptr;
		const USoundBase* Sound = Row ? Row->Sound.LoadSynchronous() : nullptr;
		// usta se hybou presne tak dlouho, jak dlouho zni hlas
		Test->TestTrue(FString::Printf(TEXT("veta %s je namluvena"), *Line), Sound && FMath::Abs(Row->Mouth.Num() / FVoiceRow::Rate - Sound->GetDuration()) < 1.2f);
	}

	void Next(double Now)
	{
		++Step;
		StepTime = Now;
	}

	FAutomationTestBase* Test;
	TArray<ASmith*> People;
	double StepTime = 0.0;
	float Widest = 0.0f;
	int32 Step = 0;
	int32 Index = 0;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWorldFacesTest, "Yamurath.World.Faces", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FWorldFacesTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(WorldMap, true);
	if (int32 Quality = 0; FParse::Value(FCommandLine::Get(), TEXT("Kvalita="), Quality))
	{
		SMetinMenu::ApplyQuality(Quality);
	}
	ADD_LATENT_AUTOMATION_COMMAND(FWorldFacesCommand(this));
	return true;
}

/** Hrdina projde stezkou z namesti do bambusoveho lesa, zastavi se u mnicha a vyjde na druhe strane na cestu k bazine */
class FWorldTrailCommand : public IAutomationLatentCommand
{
public:

	explicit FWorldTrailCommand(FAutomationTestBase* InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		ACombatPlayerController* PC = World ? Cast<ACombatPlayerController>(World->GetFirstPlayerController()) : nullptr;
		ACombatCharacter* Player = PC ? PC->GetPawn<ACombatCharacter>() : nullptr;
		if (!Player)
		{
			return GetCurrentRunTime() > 60.0;
		}
		const double Now = World->GetTimeSeconds();
		if (Now < 3.0)
		{
			return false;
		}
		// ROADS[5] z make_world.py, zvonicka uprostred mytiny se obchazi kolem mnicha
		const FVector2D Road[] = { { 800, -20350 }, { 1700, -20880 }, { 3000, -21150 }, { 4800, -20650 }, { 6600, -19900 }, { 7600, -19600 }, { 8000, -18800 }, { 8700, -17600 }, { 8100, -15800 }, { 8000, -14300 } };
		const FVector At = Player->GetActorLocation();
		if (Leg == 0)
		{
			DestroyAll<AMonsterPack>(World);
			DestroyAll<AMonster>(World);
			Teleport(Player, FVector(Road[0], 0.0), 0.0f);
			Leg = 1;
			LegTime = Now;
			return false;
		}
		const FVector2D To = Road[Leg] - FVector2D(At);
		PC->SetControlRotation(FRotator(-8.0f, FVector(To, 0.0).Rotation().Yaw, 0.0f));
		Player->AddMovementInput(FVector(To.GetSafeNormal(), 0.0));
		if (Now - LegTime > 15.0)
		{
			Test->AddError(FString::Printf(TEXT("hrdina uvazl na stezce, usek %d, misto %s"), Leg, *At.ToString()));
			return true;
		}
		if (To.Size() > 120.0)
		{
			return false;
		}
		if (Leg == 5)
		{
			const AActor* Monk = nullptr;
			for (TActorIterator<ASmith> It(World); It; ++It)
			{
				if (It->Id == TEXT("Mnich") && FVector::Dist2D(It->GetActorLocation(), At) < 700.0)
				{
					Monk = *It;
				}
			}
			Test->TestNotNull(TEXT("u zvonicky stoji mnich"), Monk);
			Shot(TEXT("u_zvonicky"));
		}
		Leg++;
		LegTime = Now;
		return Leg == UE_ARRAY_COUNT(Road);
	}

private:

	FAutomationTestBase* Test;
	double LegTime = 0.0;
	int32 Leg = 0;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWorldTrailTest, "Yamurath.World.Trail", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FWorldTrailTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(WorldMap, true);
	ADD_LATENT_AUTOMATION_COMMAND(FWorldTrailCommand(this));
	return true;
}

/** Hrdina vybehne k hradu, zastavi, skoci a pak se snazi vlezt do jezirka; cestou se fotografuje jeho chuze z boku */
class FWorldWalkCommand : public IAutomationLatentCommand
{
public:

	explicit FWorldWalkCommand(FAutomationTestBase* InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		ACombatPlayerController* PC = World ? Cast<ACombatPlayerController>(World->GetFirstPlayerController()) : nullptr;
		ACombatCharacter* Player = PC ? PC->GetPawn<ACombatCharacter>() : nullptr;
		if (!Player)
		{
			return GetCurrentRunTime() > 60.0;
		}
		const double Now = World->GetTimeSeconds();
		if (Now < 3.0)
		{
			return false;
		}
		// stejna mista jako v make_world.py: hlavni cesta, pata schodiste, jeho vrchol, nadvori
		const FVector2D Road[] = { { 3260, -8500 }, { 5210, -8016 }, { 11084, -5006 }, { 12419, -4322 } };
		const FVector2D Pond(-1750, -19000);
		if (Leg == 0)
		{
			DestroyAll<AMonsterPack>(World);
			DestroyAll<AMonster>(World);
			Teleport(Player, FVector(Road[0], 0.0), FVector(Road[1] - Road[0], 0.0).Rotation().Yaw);
			Begin(Now, 1);
		}
		const double Age = Now - LegTime;
		const FVector At = Player->GetActorLocation();
		if (Leg < UE_ARRAY_COUNT(Road))
		{
			const FVector2D To = Road[Leg] - FVector2D(At);
			const FVector Way(To.GetSafeNormal(), 0.0);
			PC->SetControlRotation(FRotator(-8.0f, Way.Rotation().Yaw + 90.0f, 0.0f));
			if (To.Size() > 120.0 && !bStopping)
			{
				Player->AddMovementInput(Way);
				// do schodu se sprintuje, dokud hrdinovi vystaci dech
				if (Leg == 2)
				{
					PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::LeftShift, IE_Pressed, 1.0f));
					Fastest = FMath::Max(Fastest, Player->GetVelocity().Size2D());
					bOutOfBreath |= Age > 3.0 && !Player->IsSprinting();
				}
				if (Leg == 1 && Age > 1.2)
				{
					Series(Now, TEXT("beh"), 12, 0.05);
				}
				if (Age > 20.0)
				{
					Test->AddError(FString::Printf(TEXT("hrdina uvazl na ceste k hradu, usek %d, misto %s"), Leg, *At.ToString()));
					return true;
				}
				return false;
			}
			if (!bStopping)
			{
				Test->AddInfo(FString::Printf(TEXT("usek %d: %.1f s, vyska %.1f m"), Leg, Age, At.Z / 100.0));
				bStopping = true;
				StopTime = Now;
				Frame = 0;
			}
			const double Rest = Now - StopTime;
			if (Leg == 1 && Rest < 1.6)
			{
				if (Rest < 0.8)
				{
					Series(Now, TEXT("stop"), 8, 0.08);
				}
				else if (!bJumped)
				{
					bJumped = true;
					Frame = 0;
					PressSpace(PC);
				}
				else
				{
					Series(Now, TEXT("skok"), 9, 0.09);
				}
				return false;
			}
			if (Leg == UE_ARRAY_COUNT(Road) - 1)
			{
				Test->TestTrue(TEXT("hrdina vysel az na nadvori hradu"), At.Z > 2700.0);
				PC->SetControlRotation(FRotator(5.0f, (FVector(15000, -3000, At.Z) - At).Rotation().Yaw, 0.0f));
				Shot(TEXT("u_hradu"));
			}
			if (Leg == 2)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::LeftShift, IE_Released, 0.0f));
				Test->TestTrue(FString::Printf(TEXT("Shift zrychli beh (%.0f cm/s)"), Fastest), Fastest > 800.0);
				Test->TestTrue(TEXT("dech pri sprintu dojde"), bOutOfBreath);
			}
			Begin(Now, Leg + 1);
			return false;
		}

		// do jezirka ze sesti stran, i skokem
		const int32 Side = Leg - UE_ARRAY_COUNT(Road);
		const double Angle = Side * 60.0 + 15.0;
		const FVector Out = FRotator(0.0, Angle, 0.0).Vector();
		if (!bStopping)
		{
			bStopping = true;
			Teleport(Player, FVector(Pond, 0.0) + Out * 1000.0, Angle + 180.0f);
			Nearest = 100000.0;
			return false;
		}
		Player->AddMovementInput(-Out);
		if (Age > 1.6 && Player->GetCharacterMovement()->IsMovingOnGround())
		{
			PressSpace(PC);
		}
		Nearest = FMath::Min(Nearest, FVector2D::Distance(FVector2D(At), Pond));
		if (Age > 1.5 && !bJumped && Side == 0)
		{
			bJumped = true;
			Shot(TEXT("u_vody"));
		}
		if (Age > 3.0)
		{
			Test->AddInfo(FString::Printf(TEXT("jezirko ze strany %.0f: nejbliz stredu %.1f m"), Angle, Nearest / 100.0));
			Test->TestTrue(TEXT("hrdina zustal na brehu"), Nearest > 450.0 && Nearest < 900.0);
			Begin(Now, Leg + 1);
		}
		return Side >= 5 && Age > 3.0;
	}

private:

	static void PressSpace(APlayerController* PC)
	{
		for (const EInputEvent Event : { IE_Pressed, IE_Released })
		{
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::SpaceBar, Event, Event == IE_Pressed ? 1.0f : 0.0f));
		}
	}

	void Begin(double Now, int32 NewLeg)
	{
		Leg = NewLeg;
		LegTime = Now;
		Frame = 0;
		bStopping = bJumped = false;
	}

	void Series(double Now, const TCHAR* Name, int32 Most, double Gap)
	{
		if (Frame < Most && Now - FrameTime >= Gap)
		{
			FrameTime = Now;
			Shot(FString::Printf(TEXT("%s_%02d"), Name, Frame++));
		}
	}

	FAutomationTestBase* Test;
	double LegTime = 0.0;
	double StopTime = 0.0;
	double FrameTime = 0.0;
	double Nearest = 0.0;
	double Fastest = 0.0;
	bool bOutOfBreath = false;
	int32 Leg = 0;
	int32 Frame = 0;
	bool bStopping = false;
	bool bJumped = false;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWorldWalkTest, "Yamurath.World.Walk", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FWorldWalkTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(WorldMap, true);
	ADD_LATENT_AUTOMATION_COMMAND(FWorldWalkCommand(this));
	return true;
}

/** Natoci zabery do upoutavky, snimek po snimku do Saved/Film; zvuk a strih dela Tools/make_film.py. -Zabery=vlci+kamen toci jen nektere, -Krok=15 uklada jen kazdy patnacty snimek */
class FWorldFilmCommand : public IAutomationLatentCommand
{
public:

	virtual bool Update() override
	{
		World = AutomationCommon::GetAnyGameWorld();
		PC = World ? Cast<ACombatPlayerController>(World->GetFirstPlayerController()) : nullptr;
		Player = PC ? PC->GetPawn<ACombatCharacter>() : nullptr;
		if (!Player)
		{
			return GetCurrentRunTime() > 60.0;
		}
		if (World->GetTimeSeconds() < 3.0)
		{
			return false;
		}
		if (Scenes.IsEmpty())
		{
			Prepare();
			Cut();
			return Scenes.IsEmpty();
		}

		Player->GetStats()->Refill();
		const FScene& Scene = Scenes[Index];
		const double Time = Frame / 30.0 - Scene.Warm;
		if (Scene.Act)
		{
			Scene.Act(Time);
		}
		else
		{
			DestroyAll<AMonster>(World);
		}
		Aim(Scene, FMath::Clamp(Time / (Scene.Beats * Beat), 0.0, 1.0));

		const int32 Taken = FMath::RoundToInt32(Time * 30.0);
		if (Taken == 0)
		{
			UE_LOG(LogYamurath, Display, TEXT("ZABER %s %.3f"), Scene.Name, World->GetTimeSeconds());
		}
		// snimek se uklada az po tomto tiku, strih proto smi prijit teprve v dalsim
		const bool bOver = Taken >= FMath::RoundToInt32(Scene.Beats * Beat * 30.0);
		if (Taken >= 0 && Taken % Step == 0 && !bOver)
		{
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Film") / Scene.Name / FString::Printf(TEXT("%04d.png"), Taken), false, false);
		}
		++Frame;
		if (bOver)
		{
			++Index;
			Cut();
		}
		return Index >= Scenes.Num();
	}

private:

	/** Pri 72 uderech za minutu ma jeden presne 25 snimku */
	static constexpr double Beat = 25.0 / 30.0;

	struct FScene
	{
		const TCHAR* Name;
		int32 Beats;
		/** Kolik vterin se nenataci: nactou se textury, vyhladi obraz, rozbehnou monstra */
		double Warm;
		/** Metry na mape a vyska nad zemi; u hrdiny vpred, vpravo a nahoru od neho */
		FVector From, To, LookFrom, LookTo;
		float Fov = 60.0f;
		/** Kde stoji hrdina a kam se diva; nula = v zaberu neni */
		FVector Hero = FVector::ZeroVector;
		/** Hrdina zacne kousek pred touhle smeckou */
		FName Pack;
		/** Kdo mluvi do kamery, kterou vetu a kolikata vterina z ni je na zacatku zaberu */
		FName Person, Line;
		double Said = 0.0;
		TFunction<void(double)> Act;
		/** Kamera nejde s hrdinou, From a To jsou metry na mape */
		bool bStill = false;
		FName Armor = FName("Dragon");
	};

	void Prepare()
	{
		Player->SetLevel(14);
		Player->GetStats()->MaxHP = 1000000.0f;
		Player->GetStats()->MaxMP = 1000000.0f;
		// zadny novy level uprostred zaberu, jeho zare by vsechno prekryla
		PC->Level = 30;
		PC->EquipWeapon(FName("Moon"));
		PC->GetHUD()->bShowHUD = false;
		Camera = World->SpawnActor<ACameraActor>();
		Camera->GetCameraComponent()->bConstrainAspectRatio = false;
		FPostProcessSettings& Look = Camera->GetCameraComponent()->PostProcessSettings;
		Look.bOverride_MotionBlurAmount = true;
		Look.MotionBlurAmount = 0.22f;
		Look.bOverride_DepthOfFieldFstop = true;
		Look.DepthOfFieldFstop = 2.8f;
		Look.bOverride_DepthOfFieldFocalDistance = true;
		FParse::Value(FCommandLine::Get(), TEXT("Krok="), Step);

		const FVector Chest(0.0, 0.0, 0.2);
		Scenes = {
			{ TEXT("usvit"), 8, 6.0, FVector(66, -268, 46), FVector(38, -240, 27), FVector(-5, -165, 0), FVector(-14, -160, 6), 62.0f },
			{ .Name = TEXT("starosta"), .Beats = 6, .Warm = 6.0, .Person = FName("Starosta"), .Line = FName("Vlci_Nabidka"), .Said = 3.0 },
			{ TEXT("jezero"), 6, 4.0, FVector(-234, -189, 2.6), FVector(-241.5, -195.6, 1.7), FVector(-253, -200, 1.2), FVector(-254, -200, 1.2), 55.0f },
			{ TEXT("vodopad"), 6, 5.0, FVector(-331, -181, 1.6), FVector(-339, -186.5, 3.4), FVector(-355, -190, 7), FVector(-356, -190, 9), 62.0f },
			{ TEXT("bambus"), 6, 4.0, FVector(50, -205.7, 1.5), FVector(68, -198.6, 1.9), FVector(84, -196, 2.4), FVector(84, -196, 2.3), 64.0f },
			{ .Name = TEXT("mnich"), .Beats = 6, .Warm = 6.0, .Person = FName("Mnich"), .Line = FName("Pagoda_Dik"), .Said = 4.1 },
			{ TEXT("hrdina"), 4, 3.0, FVector(4.8, 0.5, -0.4), FVector(4.0, -0.4, 0.3), FVector(0, 0, 0.3), FVector(0, 0, 0.35), 48.0f, FVector(55.5, -203.4, 22.6), NAME_None, NAME_None, NAME_None, 0.0, [this](double Time)
				{
					DestroyAll<AMonster>(World);
					Once(0, Time > 0.4, [this] { Player->GetSkills()->Use(0); });
					if (Time > -1.5)
					{
						Player->AddMovementInput(Ahead, 0.35f);
					}
				}, false, FName("Knight") },
			{ TEXT("beh"), 4, 3.0, FVector(-3.4, 1.6, 0.3), FVector(-4.6, -1.6, 1.1), FVector(4, 0, 0.6), FVector(4, 0, 0.8), 66.0f, FVector(0.4, -188, 84.0), NAME_None, NAME_None, NAME_None, 0.0, [this](double Time)
				{
					DestroyAll<AMonster>(World);
					if (Time > -1.0)
					{
						// cesta z vesnice zataci, viz path_x v Tools/make_world.py
						const FVector2D Path[] = { { 0.4, -188 }, { 1.3, -182 }, { 2.8, -176 }, { 5.0, -170 }, { 7.9, -164 }, { 11.5, -158 }, { 15.4, -152 }, { 19.6, -146 } };
						for (const FVector2D& Point : Path)
						{
							if (Point.Y * 100.0 > Player->GetActorLocation().Y + 300.0)
							{
								Ahead = FMath::VInterpTo(Ahead, (FVector(Point * 100.0, 0.0) - Player->GetActorLocation()).GetSafeNormal2D(), 1.0f / 30.0f, 3.0f).GetSafeNormal2D();
								break;
							}
						}
						Player->AddMovementInput(Ahead);
					}
				}, false, FName("Knight") },
			{ TEXT("vlci"), 8, 1.6, FVector(-4.8, -3.6, 0.6), FVector(-2.0, 5.8, 1.2), Chest, Chest, 62.0f, FVector::ZeroVector, FName("AlphaWolf"), NAME_None, NAME_None, 0.0, [this](double Time)
				{
					Fight();
					Once(0, Time > 3.0, [this] { Player->GetSkills()->Use(1); });
				}, false, FName("Radiant") },
			{ TEXT("kamen"), 8, 2.5, FVector(-72.0, -138.4, 1.2), FVector(-61.5, -139.6, 2.6), FVector(-66, -132.6, 1.9), FVector(-66, -132.6, 1.6), 64.0f, FVector(-66, -135.6, 90.0), NAME_None, NAME_None, NAME_None, 0.0, [this](double Time)
				{
					const auto Hit = [this](float Part)
					{
						for (TActorIterator<AMetinStone> It(World); It; ++It)
						{
							if (FVector::Dist2D(It->GetActorLocation(), Player->GetActorLocation()) < 1500.0f)
							{
								It->ApplyDamage(It->GetStats()->MaxHP * Part + It->GetStats()->Defense, Player, It->GetActorLocation(), FVector::ZeroVector);
							}
						}
					};
					if (Time < 0.0)
					{
						DestroyAll<AMonster>(World);
						return;
					}
					Once(0, Time > 0.5, [&Hit] { Hit(0.45f); });
					if (Time > 1.2)
					{
						Fight();
					}
					Once(1, Time > 2.6, [this] { Player->GetSkills()->Use(3); });
					Once(2, Time > 4.6, [&Hit] { Hit(100.0f); });
				}, true, FName("Lion") },
			{ TEXT("hrad"), 6, 5.0, FVector(206, -126, 34), FVector(180, -128, 42), FVector(146, -20, 24), FVector(140, -8, 28), 52.0f },
			{ .Name = TEXT("general"), .Beats = 6, .Warm = 6.0, .Person = FName("General"), .Line = FName("Skreti_Nabidka"), .Said = 2.75 },
			{ TEXT("skreti"), 8, 4.5, FVector(-6.4, 3.6, 0.8), FVector(-5.4, -4.6, 2.0), FVector(1, 0, 0.3), FVector(1, 0, 0.2), 64.0f, FVector(19, 171, 146.0), NAME_None, NAME_None, NAME_None, 0.0, [this](double Time)
				{
					if (Time > -1.0)
					{
						Fight();
					}
					Once(0, Time > 1.6, [this] { Player->GetSkills()->Use(3); });
					Once(1, Time > 4.4, [this] { Player->GetSkills()->Use(1); });
				}, false, FName("Tiger") },
			{ TEXT("bazina"), 4, 1.6, FVector(-4.4, 1.2, -0.2), FVector(-5.4, -1.6, 0.8), FVector(4, 0, 0.4), FVector(4, 0, 0.3), 66.0f, FVector::ZeroVector, FName("Raptor"), NAME_None, NAME_None, 0.0, [this](double Time) { Fight(); } },
			{ .Name = TEXT("duch"), .Beats = 4, .Warm = 5.0, .Person = FName("Duch"), .Line = FName("Mrtvi_Dik"), .Said = -0.5 },
			{ TEXT("lava"), 6, 1.6, FVector(-6.6, -4.4, -0.1), FVector(-5.6, 4.4, 1.4), FVector(1.5, 0, 0.9), FVector(1.5, 0, 0.8), 66.0f, FVector::ZeroVector, FName("FireLord"), NAME_None, NAME_None, 0.0, [this](double Time)
				{
					Fight();
					Once(0, Time > 2.4, [this] { Player->GetSkills()->Use(1); });
				} },
			{ TEXT("brany"), 6, 4.0, FVector(-59.6, 192, 1.6), FVector(-60.6, 216, 2.0), FVector(-61, 250, 2.4), FVector(-61, 268, 2.6), 64.0f },
			{ .Name = TEXT("poustevnik"), .Beats = 6, .Warm = 9.6, .Person = FName("Poustevnik"), .Line = FName("Zkouska_Dik"), .Said = 7.7 },
			{ TEXT("konec"), 12, 4.0, FVector(107.6, -51.7, 1.7), FVector(103.6, -53.8, 3.2), FVector(150, -30, 8), FVector(150, -30, 11), 78.0f, FVector(113.2, -48.9, 27.0), NAME_None, NAME_None, NAME_None, 0.0, [this](double Time)
				{
					DestroyAll<AMonster>(World);
					Once(0, Time > 0.8, [this] { Player->GetSkills()->Use(0); });
				}, true } };
		if (FString Only; FParse::Value(FCommandLine::Get(), TEXT("Zabery="), Only))
		{
			TArray<FString> Names;
			Only.ParseIntoArray(Names, TEXT("+"));
			Scenes.RemoveAll([&Names](const FScene& Scene) { return !Names.Contains(Scene.Name); });
		}
	}

	/** Prechod na dalsi zaber */
	void Cut()
	{
		if (Speaker)
		{
			Speaker->ShowPortrait(false);
			Speaker->Say(NAME_None);
			Speaker = nullptr;
		}
		if (Index >= Scenes.Num())
		{
			return;
		}
		const FScene& Scene = Scenes[Index];
		Frame = 0;
		Done.Reset();
		Player->DoComboAttackEnd();
		if (const FArmorRow* Row = PC->GetArmorTable()->FindRow<FArmorRow>(Scene.Armor, TEXT("Film")))
		{
			Player->GetMesh()->SetSkeletalMesh(Row->Mesh.LoadSynchronous());
		}
		PC->SetViewTarget(Camera);
		Camera->GetCameraComponent()->SetFieldOfView(Scene.Fov);

		FVector Place = OnGround(World, FVector(Scene.Hero.X, Scene.Hero.Y, 0.0));
		float Yaw = Scene.Hero.Z;
		if (!Scene.Pack.IsNone())
		{
			for (TActorIterator<AMonsterPack> It(World); It; ++It)
			{
				if (It->Monster == Scene.Pack)
				{
					// cerstva smecka na stejnem miste, puvodni mohl smazat predchozi zaber
					FActorSpawnParameters Same;
					Same.Template = *It;
					AMonsterPack* Fresh = World->SpawnActor<AMonsterPack>(It->GetClass(), FTransform::Identity, Same);
					Fresh->SetActorLocation(It->GetActorLocation());
					if (Scene.Pack == FName("AlphaWolf"))
					{
						// at boj vydrzi cely zaber
						Fresh->Count = 6;
						Fresh->Level = 13;
					}
					It->Destroy();
					Place = It->GetActorLocation() - FVector(0.0, 1000.0, 0.0);
					Yaw = 90.0f;
					break;
				}
			}
		}
		else if (!Scene.Person.IsNone())
		{
			Speaker = FindPerson(World, Scene.Person);
			Speaker->ShowPortrait(true);
			PC->SetViewTarget(Speaker);
			const FVector Eye = Speaker->Portrait->GetComponentLocation();
			Place = Eye + (Eye - Speaker->GetActorLocation()).GetSafeNormal2D() * 250.0;
			Yaw = (Speaker->GetActorLocation() - Eye).Rotation().Yaw;
		}
		else if (Scene.Hero.IsZero())
		{
			// hrac jde s kamerou, aby se nacetly spravne textury
			const FVector Eye = OnGround(World, Scene.From);
			const FVector Way = (OnGround(World, Scene.LookFrom) - Eye).GetSafeNormal2D();
			Place = Eye - Way * 300.0;
			Yaw = Way.Rotation().Yaw;
		}
		bWithHero = !Scene.Pack.IsNone() || !Scene.Hero.IsZero();
		Player->SetActorHiddenInGame(!bWithHero);
		Teleport(Player, Place, Yaw);
		Ahead = FRotator(0.0f, Yaw, 0.0f).Vector();
		Center = Player->GetActorLocation();
	}

	void Aim(const FScene& Scene, double Part)
	{
		// na zacatku a na konci se kamera jen neznatelne zpomali, jinak jede stejne rychle
		Part = FMath::Lerp(Part, FMath::SmoothStep(0.0, 1.0, Part), 0.4);
		if (Speaker)
		{
			// tesnejsi zaber nez ve hre: dole neni okno s rozhovorem
			Speaker->Portrait->SetFieldOfView(FMath::Lerp(43.0f, 36.0f, static_cast<float>(Part)));
			Speaker->Portrait->SetWorldRotation((Speaker->Mesh->GetSocketLocation(FName("head")) + FVector(0.0, 0.0, 5.0) - Speaker->Portrait->GetComponentLocation()).Rotation());
			Once(0, Frame / 30.0 >= Scene.Warm - Scene.Said, [&] { Speaker->Say(Scene.Line); });
			return;
		}
		FVector Eye = FMath::Lerp(Scene.From, Scene.To, Part);
		FVector Target = FMath::Lerp(Scene.LookFrom, Scene.LookTo, Part);
		if (bWithHero && !Scene.bStill)
		{
			Center = FMath::VInterpTo(Center, Player->GetActorLocation(), 1.0f / 30.0f, 7.0f);
			const FRotator Turn(0.0f, Ahead.Rotation().Yaw, 0.0f);
			Eye = Center + Turn.RotateVector(Eye * 100.0);
			Target = Center + Turn.RotateVector(Target * 100.0);
			Eye.Z = FMath::Max(Eye.Z, OnGround(World, FVector(Eye.X / 100.0, Eye.Y / 100.0, 0.0)).Z + 25.0);
		}
		else
		{
			Eye = FMath::Lerp(OnGround(World, Scene.From), OnGround(World, Scene.To), Part);
			Target = FMath::Lerp(OnGround(World, Scene.LookFrom), OnGround(World, Scene.LookTo), Part);
		}
		Camera->SetActorLocationAndRotation(Eye, (Target - Eye).Rotation());
		// ostry hrdina a mekke pozadi; krajina je ostra cela, nula hloubku ostrosti vypne
		Camera->GetCameraComponent()->PostProcessSettings.DepthOfFieldFocalDistance = bWithHero ? static_cast<float>(FVector::Dist(Eye, Player->GetActorLocation())) : 0.0f;
	}

	/** Hrdina si najde nejblizsi monstrum a seka do nej */
	void Fight()
	{
		AMonster* Nearest = nullptr;
		double Best = 2500.0;
		for (TActorIterator<AMonster> It(World); It; ++It)
		{
			const double Far = FVector::Dist2D(It->GetActorLocation(), Player->GetActorLocation());
			if (!StatsOf(*It)->IsDead() && Far < Best)
			{
				Best = Far;
				Nearest = *It;
			}
		}
		if (Nearest)
		{
			Player->AddMovementInput((Nearest->GetActorLocation() - Player->GetActorLocation()).GetSafeNormal2D());
		}
		if (Nearest && Best < 320.0)
		{
			Player->DoComboAttackStart();
		}
		else
		{
			Player->DoComboAttackEnd();
		}
	}

	/** V kazdem zaberu jen jednou, Key rozlisi vic udalosti v jednom zaberu */
	void Once(int32 Key, bool bNow, TFunctionRef<void()> Do)
	{
		if (bNow && !Done.Contains(Key))
		{
			Done.Add(Key);
			Do();
		}
	}

	UWorld* World = nullptr;
	ACombatPlayerController* PC = nullptr;
	ACombatCharacter* Player = nullptr;
	ACameraActor* Camera = nullptr;
	ASmith* Speaker = nullptr;
	TArray<FScene> Scenes;
	TSet<int32> Done;
	FVector Ahead = FVector::ForwardVector;
	FVector Center = FVector::ZeroVector;
	int32 Index = 0;
	int32 Frame = 0;
	int32 Step = 1;
	bool bWithHero = false;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWorldFilmTest, "Yamurath.World.Film", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FWorldFilmTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(WorldMap, true);
	Scalability::FQualityLevels Ultra;
	Ultra.SetFromSingleQualityLevel(4);
	Scalability::SetQualityLevels(Ultra);
	// film se nataci snimek po snimku, na rychlosti nezalezi: stupen Extrem; obraz uz ma 1440 radku, vetsi vypocet by se do 4 GB nevesel
	UE::ConfigUtilities::ApplyCVarSettingsFromIni(TEXT("Extrem@1"), *GScalabilityIni, ECVF_SetByScalability);
	const TPair<const TCHAR*, float> Finer[] = {
		{ TEXT("r.ScreenPercentage"), 100.0f }, { TEXT("r.MotionBlurQuality"), 4.0f }, { TEXT("r.BloomQuality"), 5.0f }, { TEXT("r.MaxAnisotropy"), 16.0f } };
	for (const TPair<const TCHAR*, float>& Setting : Finer)
	{
		if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Setting.Key))
		{
			Variable->Set(Setting.Value, ECVF_SetByCode);
		}
	}
	ADD_LATENT_AUTOMATION_COMMAND(FWorldFilmCommand());
	return true;
}

/** Pul minuty rychle stridat kvalitu a skakat mezi smeckami: postavy se pri tom porad vytvareji znovu, na tom hra v Unrealu 5.9 padala (SkeletalRenderGPUSkin.cpp, morph targets). */
class FWorldSwitchCommand : public IAutomationLatentCommand
{
public:

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		ACombatCharacter* Player = World && World->GetFirstPlayerController() ? World->GetFirstPlayerController()->GetPawn<ACombatCharacter>() : nullptr;
		if (!Player)
		{
			return GetCurrentRunTime() > 60.0;
		}
		const double Now = FPlatformTime::Seconds();
		if (Now < Next)
		{
			return false;
		}
		Next = Now + 0.4;
		Player->GetStats()->MaxHP = 1000000.0f;
		Player->GetStats()->Refill();
		SMetinMenu::ApplyQuality(Step % 5);
		GEngine->SetMaxFPS(40.0f);
		if (Step % 3 == 0)
		{
			TArray<AMonsterPack*> Packs;
			for (TActorIterator<AMonsterPack> It(World); It; ++It)
			{
				Packs.Add(*It);
			}
			if (Packs.Num() > 0)
			{
				Player->TeleportTo(AMonster::FindGround(World, Packs[Step / 3 * 5 % Packs.Num()]->GetActorLocation()) + FVector(0.0, 0.0, 95.0), FRotator::ZeroRotator, false, true);
			}
		}
		if (++Step < 80)
		{
			return false;
		}
		SMetinMenu::ApplyQuality(2);
		return true;
	}

private:

	double Next = 0.0;
	int32 Step = 0;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWorldSwitchTest, "Yamurath.World.Switch", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FWorldSwitchTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(WorldMap, true);
	ADD_LATENT_AUTOMATION_COMMAND(FWorldSwitchCommand());
	return true;
}

#endif
