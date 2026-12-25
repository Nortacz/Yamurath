// Zkouska uvodni obrazovky a nastaveni skutecnymi kliky: ctyri postavy, jazyk a vlastni klavesy.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Combat/KeyBindings.h"
#include "Combat/Language.h"
#include "Combat/MetinHudWidget.h"
#include "Combat/SMetinMenu.h"
#include "Combat/SMetinTitle.h"
#include "Combat/SInventoryPanel.h"
#include "Combat/STalkPanel.h"
#include "Combat/StatsComponent.h"
#include "CombatCharacter.h"
#include "CombatPlayerController.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "InputKeyEventArgs.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "Tests/AutomationCommon.h"
#include "UObject/UObjectIterator.h"
#include "UnrealClient.h"
#include "Widgets/Text/STextBlock.h"
#include "World/TestMouse.h"

class FMenuCommand : public IAutomationLatentCommand
{
public:

	explicit FMenuCommand(FAutomationTestBase* InTest) : Test(InTest)
	{
		Then(5.0, [this]()
		{
			OldLanguage = Language::Get();
			Language::Set(0);
			KeyBindings::Reset();
			for (int32 Slot = 1; Slot <= ACombatPlayerController::MaxCharacters; ++Slot)
			{
				PC->DeleteCharacter(Slot);
			}
			Store(1, TEXT("Tonda"), 7);
			Store(2, TEXT("Hanka"), 3);
			PC->OpenTitle();
		});
		Then(2.5, [this]()
		{
			Test->TestTrue(TEXT("uvod se diva na vesnici"), PC->GetViewTarget()->ActorHasTag(FName("Uvod")));
			Test->TestFalse(TEXT("jmenovky jsou na uvodu schovane"), PC->GetHUD()->bShowHUD);
			Tap(EKeys::I);
			Test->TestTrue(TEXT("inventar se pres uvod neotevre"), !PC->GetInventoryPanel());
			Test->TestFalse(TEXT("na uvodu se nic neuklada"), PC->SaveProgress());
			Shot(TEXT("uvod"));
		});
		Then(0.5, [this]() { PC->GetTitlePanel()->SetVisibility(EVisibility::Hidden); });
		Then(0.3, [this]() { Shot(TEXT("uvod_pozadi")); }); // cisty zaber pro obrazek pri spousteni, viz Tools/make_title.py
		Then(0.3, [this]() { PC->GetTitlePanel()->SetVisibility(EVisibility::Visible); });

		// vyber postav
		Then(0.4, [this]() { Click(TEXT("Hrat")); });
		Then(3.0, [this]()
		{
			Test->TestTrue(TEXT("Hrat otevre vyber postav"), !Title(TEXT("Misto4")).IsZero());
			Check(1, TEXT("Tonda"), 7);
			Check(2, TEXT("Hanka"), 3);
			Check(3, TEXT(""), 0);
			Click(TEXT("Misto1"));
		});
		Then(0.5, [this]() { Click(TEXT("Vlevo")); });
		Then(0.3, [this]()
		{
			Test->TestEqual(TEXT("sipka vlevo jde dokola"), PC->GetChosenSlot(), 4);
			Click(TEXT("Vpravo"));
		});
		Then(0.6, [this]()
		{
			Test->TestEqual(TEXT("sipka vpravo jde dokola"), PC->GetChosenSlot(), 1);
			Shot(TEXT("postavy"));
		});
		Then(0.5, [this]() { Click(TEXT("Misto2")); });
		Then(0.5, [this]()
		{
			Test->TestTrue(TEXT("hrdina je vybrana postava"), PC->Level == 3 && Player->GetStats()->Level == 3 && PC->GetCharacterName() == TEXT("Hanka"));
			Click(TEXT("Smazat"));
		});
		Then(0.3, [this]()
		{
			Check(2, TEXT("Hanka"), 3); // jedno kliknuti nestaci
			Shot(TEXT("postavy_smazat"));
		});
		Then(0.2, [this]() { Click(TEXT("SmazatNe")); });
		Then(0.3, [this]()
		{
			Check(2, TEXT("Hanka"), 3);
			Test->TestTrue(TEXT("okenko se zavrelo"), Title(TEXT("SmazatAno")).IsZero());
			Click(TEXT("Smazat"));
		});
		Then(0.3, [this]() { Click(TEXT("SmazatAno")); });
		Then(0.3, [this]()
		{
			Check(2, TEXT(""), 0);
			Check(1, TEXT("Tonda"), 7);
			Click(TEXT("Misto3"));
		});
		Then(0.3, [this]() { Click(TEXT("Vytvorit")); });
		Then(0.3, [this]()
		{
			Test->TestNotNull(TEXT("bez jmena postava nevznikne"), PC->GetTitlePanel());
			Click(TEXT("Jmeno"));
			for (const TCHAR Letter : FString(TEXT("Žofie")))
			{
				FSlateApplication::Get().ProcessKeyCharEvent(FCharacterEvent(Letter, FModifierKeysState(), 0, false));
			}
			Shot(TEXT("postavy_nova"));
		});
		Then(0.4, [this]() { Click(TEXT("Vytvorit")); });
		Then(2.5, [this]()
		{
			Test->TestNull(TEXT("s novou postavou se uvod zavre"), PC->GetTitlePanel());
			Test->TestTrue(TEXT("nova postava zacina od zacatku"), PC->SaveSlot == 3 && PC->Level == 1 && PC->Yang == 0 && PC->GetCharacterName() == TEXT("Žofie"));
			Test->TestTrue(TEXT("kamera se vratila za hrdinu"), PC->GetViewTarget() == Player && PC->GetHUD()->bShowHUD);
			Shot(TEXT("po_uvodu"));
		});
		Then(0.2, [this]()
		{
			PC->Yang = 55;
			Tap(EKeys::Escape);
		});

		// jazyk
		Then(0.4, [this]() { Shot(TEXT("nastaveni")); });
		Then(0.2, [this]() { ClickMenu(TEXT("Zvuk")); });
		Then(0.4, [this]() { Shot(TEXT("nastaveni_zvuk")); });
		Then(0.2, [this]() { ClickMenu(TEXT("Zpet")); });
		Then(0.4, [this]() { ClickMenu(TEXT("Grafika")); });
		Then(0.4, [this]() { Shot(TEXT("nastaveni_grafika")); });
		Then(0.2, [this]() { ClickMenu(TEXT("Zpet")); });
		Then(0.4, [this]() { ClickMenu(TEXT("Jazyk")); });
		Then(0.4, [this]() { Shot(TEXT("nastaveni_jazyk")); });
		Then(0.2, [this]() { ClickMenu(FName("Rec", 2)); });
		Then(0.4, [this]()
		{
			Test->TestEqual(TEXT("jazyk je anglictina"), Language::Get(), 1);
			Test->TestEqual(TEXT("vec ma anglicke jmeno"), PC->GetItemName(FName("Novice")), FString(TEXT("Wolf Fang")));
			NoCzech(TEXT("nastaveni"));
			ClickMenu(TEXT("Zpet"));
		});
		Then(0.4, [this]() { NoCzech(TEXT("hlavni nastaveni")); ClickMenu(TEXT("Ovladani")); });

		// vlastni klavesa: mapa z M na K, pak otaceni kamery na klavesu
		Then(0.4, [this]() { NoCzech(TEXT("ovladani")); Shot(TEXT("nastaveni_ovladani")); });
		Then(0.2, [this]() { ClickMenu(FName("Klavesa", static_cast<int32>(EGameKey::Map) + 1)); });
		Then(0.4, [this]() { Shot(TEXT("nastaveni_ceka")); });
		Then(0.2, [this]() { PressSlate(EKeys::K); });
		Then(0.4, [this]()
		{
			Test->TestTrue(TEXT("mapa je na K"), KeyBindings::Get(EGameKey::Map) == EKeys::K);
			ClickMenu(FName("Klavesa", static_cast<int32>(EGameKey::Inventory) + 1));
		});
		Then(0.4, [this]() { PressSlate(EKeys::K); });
		Then(0.4, [this]()
		{
			Test->TestTrue(TEXT("obsazena klavesa se vymeni"), KeyBindings::Get(EGameKey::Inventory) == EKeys::K && KeyBindings::Get(EGameKey::Map) == EKeys::I);
			ClickMenu(FName("Klavesa", static_cast<int32>(EGameKey::Attack) + 1));
		});
		Then(0.4, [this]() { PressSlate(EKeys::Escape); });
		Then(0.4, [this]()
		{
			Test->TestTrue(TEXT("Esc klavesu nezmeni"), KeyBindings::Get(EGameKey::Attack) == EKeys::LeftMouseButton);
			ClickMenu(TEXT("Zpet"));
		});
		Then(0.4, [this]() { ClickMenu(TEXT("Zavrit")); });
		Then(0.4, [this]()
		{
			Test->TestNull(TEXT("nastaveni se zavre"), PC->GetMenuPanel());
			Tap(EKeys::M);
			Test->TestFalse(TEXT("stara klavesa M uz nic nedela"), IsMapOpen());
			Tap(EKeys::I);
		});
		Then(0.6, [this]()
		{
			Test->TestTrue(TEXT("mapa se otevre novou klavesou"), IsMapOpen());
			Shot(TEXT("mapa_anglicky"));
		});
		Then(0.6, [this]() { Tap(EKeys::I); Tap(EKeys::K); });
		Then(0.6, [this]()
		{
			Test->TestTrue(TEXT("inventar se otevre novou klavesou"), !IsMapOpen() && PC->GetInventoryPanel());
			NoCzech(TEXT("inventar"));
			Shot(TEXT("inventar_anglicky"));
		});
		Then(0.2, [this]()
		{
			Tap(EKeys::K);
			Tap(EKeys::J);
		});
		Then(0.6, [this]()
		{
			NoCzech(TEXT("denik"));
			Shot(TEXT("denik_anglicky"));
		});
		Then(0.2, [this]()
		{
			Tap(EKeys::J);
			KeyBindings::Set(EGameKey::Camera, EKeys::C);
			Press(EKeys::C, true);
		});
		Then(0.4, [this]()
		{
			Test->TestTrue(TEXT("kamera na klavese vezme mys"), GEngine->GameViewport->GetGameViewportWidget()->HasMouseCapture());
			Yaw = PC->GetControlRotation().Yaw;
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX, IE_Axis, 20.0f));
		});
		Then(0.3, [this]()
		{
			Test->TestFalse(TEXT("kamera se s klavesou toci"), FMath::IsNearlyEqual(PC->GetControlRotation().Yaw, Yaw, 0.5));
			Press(EKeys::C, false);
		});
		Then(0.4, [this]()
		{
			Test->TestFalse(TEXT("po pusteni je mys zase volna"), GEngine->GameViewport->GetGameViewportWidget()->HasMouseCapture());
			KeyBindings::Reset();

			// zpatky na uvod: postup nove postavy zustal, Tondova postava je beze zmeny
			PC->SaveProgress();
			PC->OpenTitle();
			Check(1, TEXT("Tonda"), 7);
			Check(3, TEXT("Žofie"), 1);
			PC->ChooseCharacter(3);
			Test->TestEqual(TEXT("nova postava si pamatuje Yangy"), PC->Yang, 55);
			Test->TestEqual(TEXT("naposled hrana postava je predvybrana"), PC->GetChosenSlot(), 3);
			for (int32 Slot = 1; Slot <= ACombatPlayerController::MaxCharacters; ++Slot)
			{
				PC->DeleteCharacter(Slot);
			}
			Language::Set(OldLanguage);

			// zmena postavy ze hry nacte svet znovu
			OldPC = PC;
			PC->CloseTitle();
			PC->ToggleMenu();
		});
		Then(0.4, [this]() { ClickMenu(TEXT("Postava")); });
		Then(3.0, [this]()
		{
			Test->TestTrue(TEXT("zmena postavy zacne s novym svetem"), PC != OldPC && !PC->GetWorld()->IsPaused() && !PC->GetMenuPanel());
			Test->TestTrue(TEXT("nacetl se stejny svet"), PC->GetWorld()->GetMapName().EndsWith(TEXT("Lvl_World")));
			PC->OpenTitle();
			Test->TestNotNull(TEXT("uvod jde po navratu otevrit"), PC->GetTitlePanel());
		});
	}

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

		// cas sveta by se zmenou postavy zacal znovu od nuly
		const double Now = FApp::GetCurrentTime();
		if (StepTime == 0.0)
		{
			StepTime = Now;
		}
		if (Now - StepTime >= Steps[Step].Key)
		{
			Steps[Step].Value();
			StepTime = Now;
			++Step;
		}
		return Step >= Steps.Num();
	}

private:

	/** Dalsi krok az po tolika vterinach od minuleho */
	void Then(double Wait, TFunction<void()> Action)
	{
		Steps.Emplace(Wait, MoveTemp(Action));
	}

	static void Shot(const TCHAR* Name)
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("PlayTest") / Name + FString(TEXT(".png")), true, false);
	}

	void Store(int32 Slot, const TCHAR* Name, int32 Level)
	{
		PC->SaveSlot = Slot;
		PC->SetCharacterName(Name);
		PC->Level = Level;
		Test->TestTrue(TEXT("postava se ulozi"), PC->SaveProgress());
	}

	void Check(int32 Slot, const TCHAR* Name, int32 Level)
	{
		const ACombatPlayerController::FCharacterInfo Info = PC->GetCharacter(Slot);
		Test->TestTrue(FString::Printf(TEXT("misto %d ma postavu \"%s\" na levelu %d, nalezeno \"%s\" %d"), Slot, Name, Level, *Info.Name, Info.Level), Info.Name == Name && Info.Level == Level);
	}

	FVector2D Title(FName Spot) const
	{
		return PC->GetTitlePanel() ? PC->GetTitlePanel()->GetCenter(Spot) : FVector2D::ZeroVector;
	}

	void Click(FName Spot)
	{
		ClickAt(Spot, Title(Spot));
	}

	void ClickMenu(FName Spot)
	{
		ClickAt(Spot, PC->GetMenuPanel() ? PC->GetMenuPanel()->GetCenter(Spot) : FVector2D::ZeroVector);
	}

	void ClickAt(FName Spot, const FVector2D& At)
	{
		if (Test->TestFalse(Spot.ToString() + TEXT(" chybi na obrazovce"), At.IsZero()))
		{
			TestMouse::Left(At, true);
			TestMouse::Left(At, false);
		}
	}

	void Press(const FKey& Key, bool bDown)
	{
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.0f : 0.0f));
	}

	void Tap(const FKey& Key)
	{
		Press(Key, true);
		Press(Key, false);
	}

	/** Klavesa pres okno, jako od hrace */
	static void PressSlate(const FKey& Key)
	{
		const FKeyEvent Event(Key, FModifierKeysState(), 0, false, 0, 0);
		FSlateApplication::Get().ProcessKeyDownEvent(Event);
		FSlateApplication::Get().ProcessKeyUpEvent(Event);
	}

	bool IsMapOpen() const
	{
		for (TObjectIterator<UMetinHudWidget> It; It; ++It)
		{
			if (It->GetWorld() == PC->GetWorld() && It->IsMapOpen())
			{
				return true;
			}
		}
		return false;
	}

	/** Projde vsechny napisy v okne hry a ohlasi ty, ktere zustaly cesky */
	void NoCzech(const TCHAR* Where)
	{
		int32 Seen = 0;
		TArray<TSharedRef<SWidget>> Open = { GEngine->GameViewport->GetGameViewportWidget().ToSharedRef() };
		while (!Open.IsEmpty())
		{
			const TSharedRef<SWidget> Widget = Open.Pop();
			if (!Widget->GetVisibility().IsVisible())
			{
				continue;
			}
			if (Widget->GetType() == FName("STextBlock"))
			{
				const FString Text = StaticCastSharedRef<STextBlock>(Widget)->GetText().ToString();
				const bool bCzech = Text != PC->GetCharacterName() && Text != TEXT("Čeština") && Text.FindLastCharByPredicate([](TCHAR Letter) { return FString(TEXT("áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ")).Contains(FString::Chr(Letter), ESearchCase::CaseSensitive); }) != INDEX_NONE;
				Test->TestFalse(FString::Printf(TEXT("%s: zustalo cesky \"%s\""), Where, *Text), bCzech);
				++Seen;
			}
			FChildren* Children = Widget->GetAllChildren();
			for (int32 Index = 0; Index < Children->Num(); ++Index)
			{
				Open.Add(Children->GetChildAt(Index));
			}
		}
		Test->AddInfo(FString::Printf(TEXT("%s: %d napisu"), Where, Seen));
	}

	FAutomationTestBase* Test;
	ACombatPlayerController* PC = nullptr;
	const ACombatPlayerController* OldPC = nullptr;
	ACombatCharacter* Player = nullptr;
	TArray<TPair<double, TFunction<void()>>> Steps;
	double StepTime = 0.0;
	double Yaw = 0.0;
	int32 Step = 0;
	int32 OldLanguage = 0;
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMenuTest, "Yamurath.World.Menu", EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FMenuTest::RunTest(const FString& Parameters)
{
	AutomationOpenMap(TEXT("/Game/Metin/Maps/Lvl_World"), true);
	ADD_LATENT_AUTOMATION_COMMAND(FMenuCommand(this));
	return true;
}

#endif
