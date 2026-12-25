#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

/** Vsechno, na co si hrac muze dat vlastni klavesu. Poradi je stejne jako v okne Ovladani */
enum class EGameKey : uint8
{
	Forward, Back, Left, Right, Sprint, Jump, Attack, Camera, ZoomIn, ZoomOut, Use,
	UseToo, Skill1, Skill2, Skill3, Skill4, HealthPotion, ManaPotion, Inventory, Journal, Map, Menu,
	Count
};

/** Hra zna jen vychozi klavesy. Co hrac opravdu zmackne, se na ne prelozi jeste pred zpracovanim vstupu, viz ACombatPlayerController::InputKey */
namespace KeyBindings
{
	/** Cesky popis radku, prelozi ho Tr */
	const TCHAR* GetLabel(EGameKey Action);

	FKey Get(EGameKey Action);

	/** Klavesu, kterou uz ma jina vec, si obe vymeni, takze nic nezustane bez klavesy */
	void Set(EGameKey Action, const FKey& Key);

	void Reset();

	/** Vychozi klavesa akce, na kterou je zmacknuta klavesa nastavena; neplatna, kdyz uz nic nedela */
	FKey Translate(const FKey& Pressed);

	/** Jmeno nastavene klavesy pro hrace */
	FString GetName(EGameKey Action);
}
