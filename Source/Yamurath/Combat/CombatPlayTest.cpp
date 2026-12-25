// Herni test: ovlada hru klavesami a overi combo, cleave, odhozeni, kameru a vyber mece.
// Spusteni: UnrealEditor-Cmd.exe Yamurath.uproject -game -ExecCmds="Automation RunTests Yamurath.;Quit"

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Combat/StatsComponent.h"
#include "Combat/WeaponRow.h"
#include "CombatCharacter.h"
#include "CombatEnemy.h"
#include "CombatPlayerController.h"
#include "Components/StaticMeshComponent.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputKeyEventArgs.h"
#include "Misc/Paths.h"
#include "RenderTimer.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"
#include "Combat/SMetinMenu.h"
#include "World/Monster.h"
#include "World/MonsterPack.h"
#include "World/TestMouse.h"

struct FComboVictim
{
	TWeakObjectPtr<ACombatEnemy> Enemy;
	float LastHP = 0.0f;
	TArray<float> Hits;
	TArray<float> Distances;
};

class FComboPlayTestCommand : public IAutomationLatentCommand
{
public:

	explicit FComboPlayTestCommand(FAutomationTestBase* InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		ACombatPlayerController* PC = World ? Cast<ACombatPlayerController>(World->GetFirstPlayerController()) : nullptr;
		ACombatCharacter* Player = PC ? PC->GetPawn<ACombatCharacter>() : nullptr;

		if (!Player)
		{
			if (GetCurrentRunTime() > 60.0)
			{
				Test->AddError(TEXT("hrac se do minuty neobjevil"));
				return true;
			}
			return false;
		}

		const double Now = World->GetTimeSeconds();

		switch (Step)
		{
		case 0: // nechat dotect nacitani
			if (Now > 4.0)
			{
				SpawnVictims(World, Player);
				Next(Now);
			}
			break;

		case 1: // drzet leve tlacitko, dokud neprojdou 4 udery
			if (Now - StepTime < 0.5)
			{
				break;
			}
			if (!bHolding)
			{
				bHolding = true;
				TestMouse::Left(TestMouse::ScreenCenter(), true);
			}
			RecordHits(Player);
			if (Victims[0].Hits.Num() >= 4 && bHolding && !bReleased)
			{
				bReleased = true;
				TestMouse::Left(TestMouse::ScreenCenter(), false);
				ReleaseTime = Now;
			}
			if ((bReleased && Now - ReleaseTime > 1.5) || Now - StepTime > 9.0)
			{
				CheckCombo(Player);
				Next(Now);
			}
			break;

		case 2: // kamera: bez praveho tlacitka se netoci, s nim ano, kolecko priblizi
			Before = PC->GetControlRotation();
			FacingBefore = Player->GetActorRotation();
			ArmBefore = Player->GetCameraBoom()->TargetArmLength;
			Axis(PC, EKeys::MouseX, 20.0f);
			Next(Now);
			break;

		case 3:
			if (Now - StepTime > 0.2)
			{
				Test->TestTrue(TEXT("bez praveho tlacitka se kamera netoci"), PC->GetControlRotation().Equals(Before, 0.01));
				Press(PC, EKeys::RightMouseButton, true);
				Next(Now);
			}
			break;

		case 4:
			Axis(PC, EKeys::MouseX, 20.0f);
			if (Now - StepTime > 0.3)
			{
				Test->TestFalse(TEXT("s pravym tlacitkem se kamera toci"), PC->GetControlRotation().Equals(Before, 0.5));
				Test->TestTrue(TEXT("hrdina se s kamerou netoci"), Player->GetActorRotation().Equals(FacingBefore, 0.5));
				Press(PC, EKeys::RightMouseButton, false);
				Press(PC, EKeys::MouseScrollUp, true);
				Press(PC, EKeys::MouseScrollUp, false);
				Next(Now);
			}
			break;

		case 5:
			if (Now - StepTime > 0.2)
			{
				Test->TestTrue(TEXT("kolecko priblizi kameru"), Player->GetCameraBoom()->TargetArmLength < ArmBefore);
				Press(PC, EKeys::SpaceBar, true);
				Press(PC, EKeys::SpaceBar, false);
				Press(PC, EKeys::I, true);
				Press(PC, EKeys::I, false);
				PC->EquipWeapon(FName("Greatsword"));
				Next(Now);
			}
			break;

		case 6: // inventar otevreny, v ruce obourucak
			bJumped |= Player->GetCharacterMovement()->IsFalling();
			if (Now - StepTime > 0.5 && !bShot)
			{
				bShot = true;
				Test->TestTrue(TEXT("mezernik skace"), bJumped);
				Shot(TEXT("inventar"));
			}
			if (Now - StepTime > 1.0)
			{
				Test->TestTrue(TEXT("vybrany mec je v ruce"), HoldsWeapon(PC, Player, FName("Greatsword")));
				FirstBody = Player;
				Player->ApplyDamage(100000.0f, nullptr, Player->GetActorLocation(), FVector::ZeroVector);
				Next(Now);
			}
			break;

		case 7: // smrt: nove telo, plne zdravi, stejny mec
			if (Player != FirstBody.Get() && Now - StepTime > 0.5)
			{
				Test->TestEqual(TEXT("po oziveni ma plne zdravi"), Player->FindComponentByClass<UStatsComponent>()->GetHPPercent(), 1.0f);
				Test->TestTrue(TEXT("mec zustal i po smrti"), HoldsWeapon(PC, Player, FName("Greatsword")));
				return true;
			}
			if (Now - StepTime > 15.0)
			{
				Test->AddError(TEXT("hrac po smrti neozil"));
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
	}

	static bool HoldsWeapon(const ACombatPlayerController* PC, const ACombatCharacter* Player, FName RowName)
	{
		const FWeaponRow* Row = PC->GetWeaponTable()->FindRow<FWeaponRow>(RowName, TEXT("test"));
		TInlineComponentArray<UStaticMeshComponent*> Meshes(Player);
		return Row && Row->Mesh && Meshes.ContainsByPredicate([Row](const UStaticMeshComponent* Mesh) { return Mesh->GetStaticMesh() == Row->Mesh; });
	}
	static void Press(APlayerController* PC, const FKey& Key, bool bDown)
	{
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.0f : 0.0f));
	}

	static void Axis(APlayerController* PC, const FKey& Key, float Delta)
	{
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Axis, Delta));
	}

	static void Shot(const FString& Name)
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("PlayTest") / Name + TEXT(".png"), true, false);
	}

	void SpawnVictims(UWorld* World, ACombatCharacter* Player)
	{
		// ostatni nepratele by test rusili
		for (TActorIterator<ACombatEnemy> It(World); It; ++It)
		{
			It->Destroy();
		}

		UClass* EnemyClass = LoadClass<ACombatEnemy>(nullptr, TEXT("/Game/Variant_Combat/Blueprints/AI/BP_CombatEnemy.BP_CombatEnemy_C"));

		for (const float Side : { -55.0f, 55.0f })
		{
			const FVector Location = Player->GetActorLocation() + Player->GetActorForwardVector() * 140.0f + Player->GetActorRightVector() * Side;
			ACombatEnemy* Enemy = World->SpawnActorDeferred<ACombatEnemy>(EnemyClass, FTransform(Player->GetActorRotation() + FRotator(0, 180, 0), Location), nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			Enemy->AutoPossessAI = EAutoPossessAI::Disabled;
			UStatsComponent* Stats = Enemy->FindComponentByClass<UStatsComponent>();
			Stats->MaxHP = 10000.0f;
			// bez AI by se jinak postava nepohnula ani po odhozeni
			Enemy->GetCharacterMovement()->bRunPhysicsWithNoController = true;
			Enemy->FinishSpawning(Enemy->GetActorTransform());

			FComboVictim& Victim = Victims.AddDefaulted_GetRef();
			Victim.Enemy = Enemy;
			Victim.LastHP = Stats->HP;
		}
	}

	void RecordHits(const ACombatCharacter* Player)
	{
		for (int32 Index = 0; Index < Victims.Num(); ++Index)
		{
			FComboVictim& Victim = Victims[Index];
			const float HP = Victim.Enemy.IsValid() ? Victim.Enemy->FindComponentByClass<UStatsComponent>()->HP : Victim.LastHP;

			if (HP < Victim.LastHP)
			{
				Victim.Hits.Add(Victim.LastHP - HP);
				Victim.Distances.Add(FVector::Dist2D(Victim.Enemy->GetActorLocation(), Player->GetActorLocation()));
				Victim.LastHP = HP;

				const UAnimInstance* Anim = Player->GetMesh()->GetAnimInstance();
				const UAnimMontage* Montage = Anim->GetCurrentActiveMontage();
				Test->AddInfo(FString::Printf(TEXT("cas %.2f nepritel %d zasah %d: %.0f, %s @ %.2f"), Player->GetWorld()->GetTimeSeconds() - StepTime, Index, Victim.Hits.Num(), Victim.Hits.Last(), *GetNameSafe(Montage), Montage ? Anim->Montage_GetPosition(Montage) : 0.0f));

				if (Index == 0)
				{
					Shot(FString::Printf(TEXT("uder%d"), Victim.Hits.Num()));
				}
			}
		}
	}

	void CheckCombo(const ACombatCharacter* Player)
	{
		for (int32 Index = 0; Index < Victims.Num(); ++Index)
		{
			const FComboVictim& Victim = Victims[Index];
			const float FinalDistance = Victim.Enemy.IsValid() ? FVector::Dist2D(Victim.Enemy->GetActorLocation(), Player->GetActorLocation()) : 0.0f;

			FString Line;
			for (int32 Hit = 0; Hit < Victim.Hits.Num(); ++Hit)
			{
				Line += FString::Printf(TEXT(" %.0f@%.0fcm"), Victim.Hits[Hit], Victim.Distances[Hit]);
			}
			Test->AddInfo(FString::Printf(TEXT("nepritel %d: zasahy%s, nakonec %.0f cm daleko"), Index, *Line, FinalDistance));

			if (Test->TestEqual(TEXT("kazdy nepritel dostane presne 4 zasahy"), Victim.Hits.Num(), 4))
			{
				Test->TestTrue(TEXT("ctvrty zasah je nejsilnejsi"), Victim.Hits[3] > FMath::Max3(Victim.Hits[0], Victim.Hits[1], Victim.Hits[2]));
				Test->TestTrue(TEXT("prvni tri udery nechaji nepritele v dosahu"), Victim.Distances[3] < 250.0f);
				Test->TestTrue(TEXT("ctvrty uder odhodi"), FinalDistance > Victim.Distances[3] + 150.0f);
			}
		}
	}

	FAutomationTestBase* Test;
	TArray<FComboVictim> Victims;
	TWeakObjectPtr<ACombatCharacter> FirstBody;
	FRotator Before = FRotator::ZeroRotator;
	FRotator FacingBefore = FRotator::ZeroRotator;
	float ArmBefore = 0.0f;
	double StepTime = 0.0;
	double ReleaseTime = 0.0;
	int32 Step = 0;
	bool bHolding = false;
	bool bReleased = false;
	bool bShot = false;
	bool bJumped = false;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatPlayTest, "Yamurath.Combat.Play", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FCombatPlayTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(TEXT("/Game/Variant_Combat/Lvl_Combat"), true);
	ADD_LATENT_AUTOMATION_COMMAND(FComboPlayTestCommand(this));
	return true;
}

/** Meri snimky 20 s behem jedne otocky kamery kolem dokola. Cil: 60 FPS ve Full HD na RX 580. */
class FPerfCommand : public IAutomationLatentCommand
{
public:

	/** InQuality 0 az 2 jako v menu. InCampName = smecka, u ktere se meri, None = na startu. */
	FPerfCommand(FAutomationTestBase* InTest, int32 InQuality, FName InCampName) : Test(InTest), Quality(InQuality), CampName(InCampName) {}

	virtual bool Update() override
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;

		if (!PC || !PC->GetPawn())
		{
			if (GetCurrentRunTime() > 60.0)
			{
				Test->AddError(TEXT("hrac se do minuty neobjevil"));
				return true;
			}
			return false;
		}

		if (Start == 0.0)
		{
			GEngine->Exec(World, TEXT("r.VSync 0"));
			SMetinMenu::ApplyQuality(Quality);
			// az po kvalite, ta limit prepise; nad cil 60 FPS staci mala rezerva, zbytek by jen topil
			GEngine->SetMaxFPS(80.0f);

			ACombatCharacter* Player = PC->GetPawn<ACombatCharacter>();
			Player->GetStats()->MaxHP = 1000000.0f;
			Player->GetStats()->Refill();
			for (TActorIterator<AMonsterPack> It(World); It; ++It)
			{
				if (It->Monster == CampName)
				{
					Player->TeleportTo(AMonster::FindGround(World, It->GetActorLocation()) + FVector(0.0, 0.0, 95.0), FRotator::ZeroRotator, false, true);
					break;
				}
			}
			for (const auto& [Place, Spot] : { MakeTuple(FName("Bambus"), FVector(7050.0, -19950.0, 0.0)), MakeTuple(FName("Hrad"), FVector(12420.0, -4320.0, 0.0)) })
			{
				if (CampName == Place)
				{
					Player->TeleportTo(AMonster::FindGround(World, Spot) + FVector(0.0, 0.0, 95.0), FRotator::ZeroRotator, false, true);
				}
			}
			Start = FPlatformTime::Seconds();
			LastFrame = Start;
		}

		const double Now = FPlatformTime::Seconds();
		const double Ms = (Now - LastFrame) * 1000.0;
		LastFrame = Now;

		// prvnich 12 s se dokresluji shadery a textury
		if (Now - Start < 12.0)
		{
			return false;
		}

		FrameMs.Add(Ms);
		// pomale snimky vypsat hned: podle casu vlaken se pozna, kdo brzdil
		if (Ms > 18.0 && Quality < 3)
		{
			UE_LOG(LogTemp, Display, TEXT("SKUB %s %d v case %.2f: %.1f ms, hra %.1f, kresleni %.1f, karta %.1f"), *CampName.ToString(), Quality, Now - Start, Ms,
				FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
		}
		GpuMs += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
		PC->SetControlRotation(PC->GetControlRotation() + FRotator(0.0, Ms * 0.018, 0.0));

		if (Now - Start < 32.0)
		{
			return false;
		}

		// rozpis, co graficka karta kresli nejdele, jen na vyzadani
		if (FParse::Param(FCommandLine::Get(), TEXT("rozpis")) && !bProfiled)
		{
			bProfiled = true;
			GEngine->Exec(World, TEXT("ProfileGPU"));
			FrameMs.Pop();
			Start = Now - 31.5;
			return false;
		}

		FrameMs.Sort();
		double Sum = 0.0;
		for (const double Frame : FrameMs)
		{
			Sum += Frame;
		}
		const double AverageFps = 1000.0 * FrameMs.Num() / Sum;
		const double LowFps = 1000.0 / FrameMs[FMath::FloorToInt(FrameMs.Num() * 0.99)];
		const FIntPoint Size = GEngine->GameViewport->Viewport->GetSizeXY();

		int32 Monsters = 0;
		for (TActorIterator<AMonster> It(World); It; ++It)
		{
			++Monsters;
		}

		Test->AddInfo(FString::Printf(TEXT("VYKON %s %dx%d kvalita %d misto %s: prumer %.0f FPS, nejhorsi 1 %% %.0f FPS, grafika %.1f ms, monster %d, snimku %d"),
			GDynamicRHI->GetName(), Size.X, Size.Y, Quality, *CampName.ToString(), AverageFps, LowFps, GpuMs / FrameMs.Num(), Monsters, FrameMs.Num()));
		// Ultra je pro silnejsi karty, na RX 580 staci, kdyz se da hrat
		const double Limit = Quality > 2 ? 30.0 : 60.0;
		Test->TestTrue(FString::Printf(TEXT("aspon %.0f FPS i v nejhorsim 1 %% snimku"), Limit), LowFps >= Limit);

		// nastaveni se uklada, proto vratit vysokou kvalitu
		SMetinMenu::ApplyQuality(2);
		return true;
	}

private:

	FAutomationTestBase* Test;
	int32 Quality;
	FName CampName;
	TArray<double> FrameMs;
	double GpuMs = 0.0;
	double Start = 0.0;
	double LastFrame = 0.0;
	bool bProfiled = false;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FScenePerfTest, "Yamurath.Perf.Scene", EAutomationTestFlags::ClientContext | EAutomationTestFlags::PerfFilter)

bool FScenePerfTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(TEXT("/Game/Variant_Combat/Lvl_Combat"), true);
	ADD_LATENT_AUTOMATION_COMMAND(FPerfCommand(this, 2, NAME_None));
	return true;
}

/** Nejhorsi mista mapy, kde na hrace utoci vsechno kolem: skreti tabor pro kazdou kvalitu z menu a skreti v lese. Vesnice neni jmeno zadne smecky, proto se meri na startu; Bambus je mytina se zvonickou. */
IMPLEMENT_COMPLEX_AUTOMATION_TEST(FWorldPerfTest, "Yamurath.Perf.World", EAutomationTestFlags::ClientContext | EAutomationTestFlags::PerfFilter)

void FWorldPerfTest::GetTests(TArray<FString>& OutNames, TArray<FString>& OutCommands) const
{
	for (const TCHAR* Run : { TEXT("4 Vesnice"), TEXT("4 Hrad"), TEXT("4 Bambus"), TEXT("0 OrcChief"), TEXT("1 OrcChief"), TEXT("2 OrcChief"), TEXT("2 Orc"), TEXT("3 OrcChief"), TEXT("3 Orc"), TEXT("2 Vesnice"), TEXT("3 Vesnice"), TEXT("2 Bambus"), TEXT("3 Bambus"), TEXT("2 Hrad"), TEXT("3 Hrad"), TEXT("0 Vesnice"), TEXT("1 Vesnice"), TEXT("2 Raptor"), TEXT("2 Samurai"), TEXT("2 Demon"), TEXT("2 Golem"), TEXT("2 Kirin") })
	{
		OutNames.Add(TEXT("Kvalita") + FString(Run).Replace(TEXT(" "), TEXT("")));
		OutCommands.Add(Run);
	}
}

bool FWorldPerfTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(TEXT("/Game/Metin/Maps/Lvl_World"), true);
	ADD_LATENT_AUTOMATION_COMMAND(FPerfCommand(this, FCString::Atoi(*Parameters), FName(*Parameters.RightChop(2))));
	return true;
}

#endif
